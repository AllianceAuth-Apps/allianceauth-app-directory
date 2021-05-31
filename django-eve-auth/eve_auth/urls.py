from django.urls import path

from . import views

urlpatterns = [
    path("callback", views.callback, name="callback"),
    path("authorize", views.authorize, name="authorize"),
    path("logout_user", views.logout_user, name="logout_user"),
]
