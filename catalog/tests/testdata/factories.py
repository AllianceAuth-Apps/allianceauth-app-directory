import random

from django.utils.timezone import now

from catalog.core.pypi import PyPiProjectAuthor, PypiProjectInfo


class FactoryError(Exception):
    pass


def create_pypi_project_author(**kwargs):
    params = {
        "name": f"name #{random.randint(1, 1_000_000)}",
        "email": "email",
    }
    params.update(kwargs)
    return PyPiProjectAuthor(**params)


def create_pypi_project_info(**kwargs):
    params = {
        "authors": [create_pypi_project_author()],
        "description": "description",
        "description_content_type": "text/markdown",
        "homepage_url": "home_page",
        "first_published": now(),
        "last_published": now(),
        "name": "name",
        "license": "license",
        "requirements": None,
        "summary": "summary",
        "version": "version",
    }
    params.update(kwargs)
    return PypiProjectInfo(**params)
