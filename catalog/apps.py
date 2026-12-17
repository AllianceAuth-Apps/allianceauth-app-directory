"""App configuration for catalog."""

from typing_extensions import override

from django.apps import AppConfig


class CatalogConfig(AppConfig):
    """Django app config for catalog."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "catalog"

    @override
    def ready(self) -> None:
        from . import signals  # noqa: F401
