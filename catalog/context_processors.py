from django.conf import settings

from .models import App, Category


def common_context(request):
    """Set context shared by all views."""
    return {
        "settings": settings,
        "categories": Category.objects.filter(apps__isnull=False).distinct(),
        "unverified_apps_count": App.objects.filter(is_verified=False).count(),
    }
