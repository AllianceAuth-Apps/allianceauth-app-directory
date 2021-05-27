from django.urls import path

from . import views

urlpatterns = [
    path("callback", views.callback, name="callback"),
    path("login", views.login, name="login"),
]
