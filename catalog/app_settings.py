"""Settings."""

from django.conf import settings


def blacklist() -> set[str]:
    """Return pypi names of blacklisted apps."""
    if not hasattr(settings, "BLACKLIST"):
        return []
    return set(settings.BLACKLIST)
