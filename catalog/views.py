import logging

# from django.contrib import messages
from django.conf import settings
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.views.generic.detail import DetailView
from django.views.generic.edit import CreateView, DeleteView, UpdateView
from django.views.generic.list import ListView

from .forms import AppForm, ReviewForm
from .models import App, Category, Review

logger = logging.getLogger(__name__)

LAST_LIST_PAGE = "last-list-page"


def common_context(request):
    """Set context shared by all views."""
    return {
        "settings": settings,
        "categories": Category.objects.filter(apps__isnull=False).distinct(),
    }


def index(request):
    return render(request, "catalog/index.html")


def faq(request):
    return render(request, "catalog/faq.html")


class AppListView(ListView):
    """Render list of apps with different filters applied."""

    def dispatch(self, request, *args, **kwargs):
        """Redirect to default category if nothing else is specified."""
        search = self.request.GET.get("search")
        category = self.kwargs.get("category")
        if not search and not category:
            default_category = Category.objects.filter(is_default=True).first()
            if default_category:
                return redirect(reverse("app-list", args=[default_category.name]))
        return super().dispatch(request, *args, **kwargs)

    def get_queryset(self):
        search = self.request.GET.get("search")
        category = self.kwargs.get("category")
        if search:
            apps_qs = (
                App.objects.filter(summary__icontains=search)
                | App.objects.filter(name__icontains=search)
                | App.objects.filter(description__icontains=search)
                | App.objects.filter(author__icontains=search)
            )
        elif category:
            if category == "all":
                apps_qs = App.objects.all()
            elif self.request.user.is_authenticated and category == "my_apps":
                apps_qs = App.objects.filter(created_by=self.request.user)
            else:
                apps_qs = App.objects.filter(category__name=category)
        else:
            apps_qs = App.objects.none()
        return apps_qs.annotate_rating_avg()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["search"] = self.request.GET.get("search")
        category = self.kwargs.get("category")
        if category:
            if category == "all":
                category_context = "all"
            else:
                try:
                    category_context = Category.objects.get(name=category)
                except Category.DoesNotExist:
                    category_context = category
        else:
            category_context = None
        context["category"] = category_context
        context["is_home"] = reverse("app-list") == self.request.get_full_path()

        self.request.session[LAST_LIST_PAGE] = self.request.path

        return context


class AppDetailView(DetailView):
    """Render detail view of an app."""

    model = App

    def get_queryset(self):
        qs = (
            super()
            .get_queryset()
            .select_related("created_by", "created_by__eve_character", "category")
            .annotate_rating_avg()
        )
        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["reviews"] = self.object.reviews.select_related(
            "author", "author__eve_character"
        )
        context["user_has_review"] = (
            self.request.user.is_authenticated
            and self.object.reviews.filter(author=self.request.user).exists()
        )
        context["last_list_page_path"] = self.request.session.get(LAST_LIST_PAGE)
        return context


class AppCreateView(LoginRequiredMixin, CreateView):
    """Render view for create a new app."""

    model = App
    form_class = AppForm

    def get_initial(self):
        default_category = Category.objects.filter(is_default=True).first()
        return {"category": default_category}

    def form_valid(self, form):
        form.instance.created_by = self.request.user
        return super().form_valid(form)


class AppUpdateView(LoginRequiredMixin, UpdateView):
    """Render view for updating an existing app."""

    model = App
    form_class = AppForm


class AppDeleteView(LoginRequiredMixin, DeleteView):
    """Render view for deleting an app after confirmation."""

    model = App
    success_url = reverse_lazy("app-list")


class ReviewCreateView(LoginRequiredMixin, CreateView):
    """Render view create a new review for an app."""

    model = Review
    form_class = ReviewForm

    def get_initial(self):
        app = get_object_or_404(App, pk=self.kwargs.get("pk"))
        return {"app": app}

    def form_valid(self, form):
        form.instance.author = self.request.user
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["app"] = get_object_or_404(App, pk=self.kwargs.get("pk"))
        return context


class ReviewDeleteView(LoginRequiredMixin, DeleteView):
    """Render view for deleting a review after confirmation."""

    model = Review
    success_url = "/catalog/apps/{app_id}"
