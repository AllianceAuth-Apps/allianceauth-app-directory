import datetime as dt
import logging

import markdown
import requests

from django.core.cache import cache
from django.utils.dateparse import parse_datetime
from django.utils.html import strip_tags
from django.utils.safestring import mark_safe

logger = logging.getLogger(__name__)


def project_info(name: str) -> dict:
    """Fetch project info from PyPI and return in."""
    data = _fetch_from_pypi_or_cache(name)
    if not data:
        return dict()
    info = data["info"]
    info["description_html"] = _description_to_html(info)
    info["last_published"] = _calc_last_published(data)
    return info


def _fetch_from_pypi_or_cache(name: str) -> dict:
    cache_key = f"PYPI_PROJECT_INFO_{name.upper()}"
    data = cache.get(cache_key)
    if not data:
        r = requests.get(f"https://pypi.org/pypi/{name}/json")
        try:
            r.raise_for_status()
        except requests.exceptions.HTTPError:
            logger.warning(
                "Failed to fetch project info from PyPI for %s", name, exc_info=True
            )
            return dict()
        data = r.json()
        cache.set(cache_key, data, 600)
    return data


def _description_to_html(info: dict) -> str:
    if info["description_content_type"] == "text/markdown":
        return mark_safe(markdown_to_html(info["description"]))
    else:
        return strip_tags(info["description"])


def _calc_last_published(data: dict) -> dt.datetime:
    return max(
        [
            parse_datetime(release[0]["upload_time"])
            for release in data["releases"].values()
        ]
    )


def markdown_to_html(markdown_text: str) -> str:
    """Convert markdown into HTML and return it."""
    html = markdown.markdown(markdown_text, extensions=["tables"])
    html = html.replace("<img ", '<img class="img-fluid" ')
    html = html.replace("<table>", '<table class="table">')
    return html
