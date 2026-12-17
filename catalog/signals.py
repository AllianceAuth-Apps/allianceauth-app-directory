"""Signal handlers for catalog."""

from packaging.utils import canonicalize_name

from django.db.models.signals import post_delete
from django.dispatch import receiver

from .models import App, DeletedApp


# A signal is needed here, because Django does not call App.delete()
# for bulk deletions and when a category is deleted with its apps.
@receiver(post_delete, sender=App)
def remember_deleted_app(instance: App, **kwargs) -> None:
    """Keep a record of every deleted app, unless a duplicate of it still exists."""
    name = canonicalize_name(instance.pypi_name)
    if name not in App.objects.normalized_pypi_names():
        DeletedApp.objects.get_or_create(pypi_name=name)
