"""Context processors for catalog."""

from django.conf import settings


def common_context(request):  # noqa: ARG001 - required by Django
    """Set context shared by all views."""

    return {"settings": settings}
