import logging

# from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.views.generic.detail import DetailView
from django.views.generic.edit import CreateView, DeleteView, UpdateView
from django.views.generic.list import ListView

from .models import App, Category

logger = logging.getLogger(__name__)

APP_UPDATE_FIELDS = ["name", "pypi_name", "category"]


def index(request):
    return redirect("app-list")


def common_context(request):
    return {"categories": Category.objects.filter(apps__isnull=False).distinct()}


class AppListView(ListView):
    def get_queryset(self):
        category = self.request.GET.get("category")
        if category:
            return App.objects.filter(category__name=category)
        search = self.request.GET.get("search")
        if search:
            return (
                App.objects.filter(summary__icontains=search)
                | App.objects.filter(name__icontains=search)
                | App.objects.filter(description__icontains=search)
            )
        return App.objects.all()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        category = self.request.GET.get("category")
        context["category"] = Category.objects.get(name=category) if category else None
        context["search"] = self.request.GET.get("search")
        return context


class AppDetailView(DetailView):

    model = App

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        return context


class AppCreateView(LoginRequiredMixin, CreateView):
    model = App
    fields = APP_UPDATE_FIELDS

    def get_initial(self):
        default_category = Category.objects.filter(is_default=True).first()
        return {"category": default_category}

    def form_valid(self, form):
        form.instance.created_by = self.request.user
        return super().form_valid(form)


class AppUpdateView(LoginRequiredMixin, UpdateView):
    model = App
    fields = APP_UPDATE_FIELDS


class AppDeleteView(LoginRequiredMixin, DeleteView):
    model = App
    success_url = reverse_lazy("app-list")
