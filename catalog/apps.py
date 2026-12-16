"""App configuration for catalog."""

from django.apps import AppConfig


class CatalogConfig(AppConfig):
    """Django app config for catalog."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "catalog"
