import datetime as dt

import requests_mock
from pytz import utc

from django.test import TestCase

from catalog.core import pypi
from catalog.tests.testdata.load_pypi import pypi_projects

MODULE_PATH = "catalog.core.pypi"


class TestPyPi(TestCase):
    @requests_mock.Mocker()
    def test_should_return_all_infos_variant_a(self, request_mocker):
        # given
        request_mocker.register_uri(
            "GET", "https://pypi.org/pypi/dummy/json", json=pypi_projects["variant_a"]
        )
        # when
        result = pypi.project_info("dummy")
        # then
        self.assertEqual(result.name, "aa-structures")
        self.assertEqual(result.author, "Erik Kalkoken")
        self.assertEqual(
            result.first_published, dt.datetime(2020, 2, 12, 14, 18, 24, tzinfo=utc)
        )
        self.assertEqual(
            result.last_published, dt.datetime(2021, 5, 22, 16, 31, 12, tzinfo=utc)
        )
        self.assertEqual(result.description, "description placeholder")

    # @requests_mock.Mocker()
    # def test_should_return_all_infos_variant_b(self, request_mocker):
    #     # given
    #     request_mocker.register_uri(
    #         "GET", "https://pypi.org/pypi/dummy/json", json=pypi_projects["variant_b"]
    #     )
    #     # when
    #     result = pypi.project_info("dummy")
    #     # then
    #     self.assertEqual(result.name, "aa-structures")
    #     # self.assertEqual(result["author"], "Erik Kalkoken")
    #     self.assertEqual(
    #         result.first_published, dt.datetime(2020, 2, 12, 14, 18, 24, tzinfo=utc)
    #     )
    #     self.assertEqual(
    #         result.last_published, dt.datetime(2023, 11, 16, 0, 40, tzinfo=utc)
    #     )
    #     self.assertEqual(result.description, "description placeholder")

    def test_should_convert_markdown_to_html(self):
        # when
        result = pypi.markdown_to_html(
            "# Structures\n![picture](https://www.example.com/dog.jpg)"
        )
        # then
        self.assertEqual(
            result,
            (
                '<h1>Structures</h1>\n<p><img class="img-fluid" alt="picture" '
                'src="https://www.example.com/dog.jpg"></p>'
            ),
        )

    def test_should_convert_markdown_to_html_with_xss_protection(self):
        # when
        result = pypi.markdown_to_html("<script>evil()</script>")
        # then
        self.assertEqual(result, "&lt;script&gt;evil()&lt;/script&gt;")

    @requests_mock.Mocker()
    def test_should_return_all_projects(self, request_mocker):
        # given
        html = """
            <body>
                <a href="#">Alpha</a>
                <a href="#">Bravo</a>
                <a href="#">Charlie</a>
            </body>
        """
        request_mocker.register_uri("GET", "https://pypi.org/simple/", text=html)
        # when
        result = pypi.projects()
        # then
        self.assertSetEqual(result, {"Alpha", "Bravo", "Charlie"})
