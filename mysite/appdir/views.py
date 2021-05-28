import logging

from django.contrib import messages
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.views.generic.detail import DetailView
from django.views.generic.edit import CreateView, DeleteView, UpdateView
from django.views.generic.list import ListView

from .models import App, Category

logger = logging.getLogger(__name__)

APP_UPDATE_FIELDS = [
    "name",
    "pypi_name",
    "summary",
    "description",
    "category",
    "homepage_url",
]


def index(request):
    messages.add_message(request, messages.INFO, "Dummy")
    logger.info("hi")
    return redirect("app-list")


def common_context(request):
    return {"categories": Category.objects.filter(apps__isnull=False).distinct()}


class AppListView(ListView):
    def get_queryset(self):
        category = self.kwargs.get("category")
        if category:
            return App.objects.filter(category__name=category)
        return App.objects.all()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        category = self.kwargs.get("category")
        if category:
            context["category"] = Category.objects.get(name=category)
        else:
            context["category"] = None
        return context


class AppDetailView(DetailView):

    model = App

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        return context


class AppCreateView(CreateView):
    model = App
    fields = APP_UPDATE_FIELDS


class AppUpdateView(UpdateView):
    model = App
    fields = APP_UPDATE_FIELDS


class AppDeleteView(DeleteView):
    model = App
    success_url = reverse_lazy("app-list")
