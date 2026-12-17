"""Signal handlers for catalog."""

from packaging.utils import canonicalize_name

from django.db.models.signals import post_delete
from django.dispatch import receiver

from .models import App, DeletedApp


@receiver(post_delete, sender=App)
def remember_deleted_app(instance: App, **kwargs) -> None:
    """Keep a record of every deleted app."""
    DeletedApp.objects.get_or_create(pypi_name=canonicalize_name(instance.pypi_name))
