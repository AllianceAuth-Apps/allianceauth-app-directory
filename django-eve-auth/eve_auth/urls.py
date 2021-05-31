from django.urls import path

from . import views

urlpatterns = [
    path("sso_login", views.sso_login, name="sso_login"),
    path("logout_user", views.logout_user, name="logout_user"),
]
