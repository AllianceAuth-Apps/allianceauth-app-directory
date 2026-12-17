"""Fetching information from the Community Creations repo.

https://gitlab.com/allianceauth/community-creations
"""

import ast
import logging
import tomllib
from dataclasses import dataclass
from http import HTTPStatus
from pathlib import PurePosixPath
from urllib.parse import urlparse

import lxml.html
import markdown
import requests

from catalog.app_settings import blacklist

README_URL = (
    "https://gitlab.com/allianceauth/community-creations/-/raw/master/README.md"
)
MAX_FILE_SIZE = 256 * 1024  # bytes

logger = logging.getLogger(__name__)


class DownloadError(Exception):
    """Error raised when a file could not be downloaded from a repository."""


class RateLimitError(DownloadError):
    """Error raised when a host rejects a download because of too many requests."""


@dataclass
class _Repo:
    """A repository mentioned in the README."""

    _HOST_NAMES = {"github.com", "gitlab.com", "bitbucket.org", "codeberg.org"}

    hostname: str
    path: PurePosixPath
    name: str
    has_pypi: bool = False

    @property
    def url(self) -> str:
        """URL of the repository."""
        return f"https://{self.hostname}{self.path}"

    @property
    def pypi_url(self) -> str:
        """Guess the name of the PyPI project"""
        return f"https://pypi.org/pypi/{self.name}/json"

    @classmethod
    def create_from_url_parts(cls, url) -> "_Repo":
        """Create new obj from URL."""
        url_parts = urlparse(url)
        path = PurePosixPath(url_parts.path)
        name = str(PurePosixPath(path.name).with_suffix(""))
        return cls(hostname=url_parts.hostname, path=path, name=name)

    @classmethod
    def create_from_urls(cls, urls) -> list["_Repo"]:
        """Create new obj from URLs."""
        repos = []
        for url in urls:
            url_parts = urlparse(url)
            if not url_parts.hostname:
                continue
            if url_parts.hostname not in cls._HOST_NAMES:
                logger.info("Ignoring link to unsupported host: %s", url)
            elif "/" not in url_parts.path.strip("/"):  # needs owner/repo
                logger.info("Ignoring link that is not a repository: %s", url)
            else:
                repos.append(_Repo.create_from_url_parts(url))
        return repos

    def declared_name(self) -> str | None:
        """Return the package name declared in the repository or None if not found.

        Raises DownloadError when the repository could not be checked.
        """
        for filename, extract_name in (
            ("pyproject.toml", _name_from_pyproject),
            ("setup.py", _name_from_setup_py),
        ):
            text = self._fetch_file(filename)
            if not text:
                continue
            try:
                name = extract_name(text)
            except (SyntaxError, ValueError, RecursionError, MemoryError) as ex:
                logger.warning(
                    "Failed to parse %s of %s: %s: %s",
                    filename,
                    self.url,
                    type(ex).__name__,
                    ex,
                )
                continue
            if name:
                return name
        return None

    def _fetch_file(self, filename: str) -> str | None:
        """Return content of a file on the default branch or None if not available.

        Raises DownloadError when the download failed.
        """
        repo_path = str(self.path).strip("/").removesuffix(".git")
        match self.hostname:
            case "github.com":
                url = f"https://raw.githubusercontent.com/{repo_path}/HEAD/{filename}"
            case "gitlab.com":
                url = f"https://gitlab.com/{repo_path}/-/raw/HEAD/{filename}"
            case "bitbucket.org" | "codeberg.org":
                url = f"https://{self.hostname}/{repo_path}/raw/HEAD/{filename}"
            case _:
                return None

        try:
            with requests.get(url, timeout=10, stream=True) as response:
                if response.status_code == HTTPStatus.NOT_FOUND:
                    return None
                if response.status_code == HTTPStatus.TOO_MANY_REQUESTS:
                    raise RateLimitError(f"Failed to fetch {url}: 429 rate limit")
                response.raise_for_status()
                content = b""
                for chunk in response.iter_content(chunk_size=8192):
                    content += chunk
                    if len(content) > MAX_FILE_SIZE:
                        logger.warning("Ignoring file that is too large: %s", url)
                        return None
        except requests.exceptions.RequestException as ex:
            raise DownloadError(f"Failed to fetch {url}: {ex}") from ex
        return content.decode("utf-8", errors="replace")


def _name_from_pyproject(text: str) -> str | None:
    """Return the package name from the content of a pyproject.toml or None."""
    data = tomllib.loads(text)
    for keys in (("project", "name"), ("tool", "poetry", "name")):
        value = data
        for key in keys:
            value = value.get(key) if isinstance(value, dict) else None
        if value and isinstance(value, str):
            return value
    return None


def _name_from_setup_py(text: str) -> str | None:
    """Return the package name from the content of a setup.py or None.

    The code is only parsed and never run. Names computed in code are not found.
    """
    for node in ast.walk(ast.parse(text)):
        match node:
            case ast.Call(
                func=ast.Name(id="setup") | ast.Attribute(attr="setup"),
                keywords=keywords,
            ):
                for keyword in keywords:
                    match keyword:
                        case ast.keyword(
                            arg="name", value=ast.Constant(value=str(name))
                        ) if name:
                            return name
    return None


def repositories() -> list[_Repo]:
    """Return all identified repositories mentioned in the README."""
    response = requests.get(README_URL, timeout=10)
    response.raise_for_status()
    html = markdown.markdown(response.text)
    root = lxml.html.fromstring(html)
    urls = [
        element.attrib["href"] for element in root.iter() if "href" in element.attrib
    ]
    b = blacklist()
    return [o for o in _Repo.create_from_urls(urls) if o.name not in b]
