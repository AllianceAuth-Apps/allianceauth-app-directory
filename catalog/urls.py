from django.urls import path

from . import views
from .views import (
    AppCreateView,
    AppDeleteView,
    AppDetailView,
    AppListView,
    AppUpdateView,
    ReviewCreateView,
    ReviewDeleteView,
)

urlpatterns = [
    path("", views.index, name="index"),
    path("faq", views.faq, name="faq"),
    path("apps/list", AppListView.as_view(), name="app-list"),
    path("apps/list/<str:category>", AppListView.as_view(), name="app-list"),
    path("apps/<int:pk>", AppDetailView.as_view(), name="app-detail"),
    path("apps/add/", AppCreateView.as_view(), name="app-create"),
    path("apps/<int:pk>/update", AppUpdateView.as_view(), name="app-update"),
    path("apps/<int:pk>/delete", AppDeleteView.as_view(), name="app-delete"),
    path("apps/<int:pk>/add_review", ReviewCreateView.as_view(), name="review-create"),
    path("reviews/<int:pk>/delete", ReviewDeleteView.as_view(), name="review-delete"),
]
