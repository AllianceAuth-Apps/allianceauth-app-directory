"""Context processors for catalog."""

from django.conf import settings

from .models import App, Category


def common_context(request):
    """Set context shared by all views."""
    my_apps_count = (
        App.objects.filter_user_apps(request.user).count()
        if request.user.is_authenticated
        else None
    )
    return {
        "settings": settings,
        "categories": Category.objects.filter(apps__isnull=False).distinct(),
        "unverified_apps_count": App.objects.filter_unverified().count(),
        "new_apps_count": App.objects.filter_new_apps().count(),
        "my_apps_count": my_apps_count,
    }
