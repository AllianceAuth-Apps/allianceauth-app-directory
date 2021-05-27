from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("appdir/", include("appdir.urls")),
    path("sso/", include("eve_auth.urls")),
]
