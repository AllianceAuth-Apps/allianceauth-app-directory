import datetime as dt
import json
from pathlib import Path
from unittest.mock import patch

import requests_mock

from django.test import TestCase

from ..helpers import pypi

MODULE_PATH = "appdir.helpers.pypi"


class TestPyPi(TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        super().setUpClass()
        pypi_file = Path(__file__).parent / "fixtures" / "pypi_project.json"
        with pypi_file.open("r", encoding="utf-8") as fp:
            cls.pypi_data = json.load(fp)

    @requests_mock.Mocker()
    @patch(MODULE_PATH + ".cache")
    def test_should_return_all_infos(self, request_mocker, cache):
        # given
        cache.get.return_value = None
        request_mocker.register_uri(
            "GET", "https://pypi.org/pypi/dummy/json", json=self.pypi_data
        )
        # when
        result = pypi.project_info("dummy")
        # then
        self.assertEqual(result["name"], "aa-structures")
        self.assertEqual(result["last_published"], dt.datetime(2021, 5, 22, 16, 31, 12))
        self.assertEqual(result["description_html"][:19], "<h1>Structures</h1>")
