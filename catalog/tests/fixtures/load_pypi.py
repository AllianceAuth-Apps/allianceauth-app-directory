import json
from pathlib import Path


def _load_pypi_project():
    pypi_file = Path(__file__).parent / "pypi_project.json"
    with pypi_file.open("r", encoding="utf-8") as fp:
        return json.load(fp)


_pypi_data = _load_pypi_project()
