"""Fetching information from the Community Creations repo.

https://gitlab.com/allianceauth/community-creations
"""

from dataclasses import dataclass
from pathlib import PurePosixPath
from urllib.parse import urlparse

import lxml.html
import markdown
import requests

README_URL = (
    "https://gitlab.com/allianceauth/community-creations/-/raw/master/README.md"
)
PYPI_ALL_REPOS = "https://pypi.org/simple/"


@dataclass
class Repo:
    hostname: str
    path: PurePosixPath
    name: str
    has_pypi: bool = False

    @property
    def pypi_url(self) -> str:
        """Guess the name of the PyPI project"""
        return f"https://pypi.org/pypi/{self.name}/json"

    @classmethod
    def create_from_url_parts(cls, url) -> "Repo":
        url_parts = urlparse(url)
        path = PurePosixPath(url_parts.path)
        name = str(PurePosixPath(path.name).with_suffix(""))
        return cls(hostname=url_parts.hostname, path=path, name=name)

    @classmethod
    def create_from_urls(cls, urls):
        repos = []
        for url in urls:
            url_parts = urlparse(url)
            if url_parts.hostname:
                repos.append(Repo.create_from_url_parts(url))
        return repos


def fetch_from_readme():
    # fetch README containing apps infos
    r = requests.get(README_URL)
    r.raise_for_status()
    html = markdown.markdown(r.text)
    root = lxml.html.fromstring(html)
    urls = [element.attrib["href"] for element in root.iter() if element.tag == "a"]
    repos = Repo.create_from_urls(urls)

    # check for pypi
    r = requests.get(PYPI_ALL_REPOS)
    r.raise_for_status()
    root = lxml.html.fromstring(r.text)
    projects = [element.text for element in root.iter() if element.tag == "a"]
    for repo in repos:
        if repo.name in projects:
            repo.has_pypi = True

    # print(repos)
    print("Has PyPI")
    print("\n".join([repo.name for repo in repos if repo.has_pypi]))
    print()
    print("No PyPI")
    print("\n".join([repo.name for repo in repos if not repo.has_pypi]))
