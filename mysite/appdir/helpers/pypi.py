import datetime as dt
import logging
from typing import Optional

import markdown
import requests

from django.utils.dateparse import parse_datetime
from django.utils.html import strip_tags
from django.utils.safestring import mark_safe

logger = logging.getLogger(__name__)


def project_info(name: str) -> dict:
    """Fetch project info from PyPI and return in."""
    data = _fetch_from_pypi(name)
    if not data:
        return dict()
    info = data["info"]
    info["last_published"] = _calc_last_published(data)
    return info


def _fetch_from_pypi(name: str) -> dict:
    r = requests.get(f"https://pypi.org/pypi/{name}/json")
    try:
        r.raise_for_status()
    except requests.exceptions.HTTPError:
        logger.warning(
            "Failed to fetch project info from PyPI for %s", name, exc_info=True
        )
        return dict()
    data = r.json()
    return data


def _calc_last_published(data: dict) -> Optional[dt.datetime]:
    releases = list(data["releases"].values())
    upload_times = [
        parse_datetime(release[0]["upload_time"]) for release in releases if release
    ]
    return max(upload_times) if upload_times else None


def markdown_to_html(markdown_text: str) -> str:
    """Convert markdown into HTML and return it."""
    html = markdown.markdown(markdown_text, extensions=["tables", "fenced_code"])
    html = html.replace("<img ", '<img class="img-fluid" ')
    html = html.replace("<table>", '<table class="table">')
    html = html.replace("<a href=", '<a target="_blank" href=')
    return mark_safe(html)


def unknown_to_html(text: str) -> str:
    return strip_tags(text)
