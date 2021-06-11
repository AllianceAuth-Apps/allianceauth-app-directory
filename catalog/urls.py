from django.urls import path

from .views import (
    AppCreateView,
    AppDeleteView,
    AppDetailView,
    AppListView,
    AppUpdateView,
    FaqView,
    IndexView,
    ReviewCreateView,
    ReviewDeleteView,
)

urlpatterns = [
    path("", IndexView.as_view(), name="index"),
    path("faq", FaqView.as_view(), name="faq"),
    path("apps/list", AppListView.as_view(), name="app-list"),
    path("apps/list/<str:category>", AppListView.as_view(), name="app-list"),
    path("apps/detail/<str:slug>", AppDetailView.as_view(), name="app-detail"),
    path("apps/add", AppCreateView.as_view(), name="app-create"),
    path("apps/update/<str:slug>", AppUpdateView.as_view(), name="app-update"),
    path("apps/delete/<str:slug>", AppDeleteView.as_view(), name="app-delete"),
    path(
        "apps/detail/<str:slug>/add_review",
        ReviewCreateView.as_view(),
        name="review-create",
    ),
    path("reviews/<int:pk>/delete", ReviewDeleteView.as_view(), name="review-delete"),
]
