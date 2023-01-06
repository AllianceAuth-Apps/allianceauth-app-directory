import datetime as dt
import json
from copy import copy
from pathlib import Path

from django.utils.timezone import now


def _load_pypi_project() -> dict:
    pypi_file = Path(__file__).parent / "pypi_project.json"
    with pypi_file.open("r", encoding="utf-8") as fp:
        return json.load(fp)


def _gen_pypi_info(first_published: dt = None, last_published: dt = None) -> dict:
    info = copy(_pypi_data["info"])
    info["first_published"] = first_published if first_published else now()
    info["last_published"] = last_published if last_published else now()
    return info


_pypi_data = _load_pypi_project()
_pypi_info = _gen_pypi_info()
