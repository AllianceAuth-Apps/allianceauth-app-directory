import datetime as dt
from copy import deepcopy
from http import HTTPStatus

import lxml.html
import pook
from pytz import utc

from django.test import TestCase, override_settings

from catalog.core import pypi
from catalog.tests.helpers import NoSocketsTestCase
from catalog.tests.testdata.load_pypi import pypi_projects

MODULE_PATH = "catalog.core.pypi"


@override_settings(AUTHOR_MAPPING={"Erik Kalkoken": ["erik"]})
class TestPyPiAuthor_CreateListFromInfo(TestCase):
    def test_should_create_from_old_variant(self):
        # given
        info = {"author": "Erik Kalkoken", "author_email": "kalkoken87@gmail.com"}
        # when
        result = pypi.PyPiProjectAuthor.create_list_from_info(info)
        # then
        obj = result[0]
        self.assertEqual(obj.name, "Erik Kalkoken")
        self.assertEqual(obj.email, "kalkoken87@gmail.com")

    def test_should_create_from_new_variant_1(self):
        # given
        info = {"author": "", "author_email": "Erik Kalkoken <kalkoken87@gmail.com>"}
        # when
        result = pypi.PyPiProjectAuthor.create_list_from_info(info)
        # then
        self.assertEqual(len(result), 1)
        obj = result[0]
        self.assertEqual(obj.name, "Erik Kalkoken")
        self.assertEqual(obj.email, "kalkoken87@gmail.com")

    def test_should_create_from_new_variant_2(self):
        # given
        info = {
            "author": "",
            "author_email": (
                "Erik Kalkoken <kalkoken87@gmail.com>, "
                "Peter Pfeufer <develop@ppfeufer.de>, "
                "Rebecca Murphy <rebecca@rcmurphy.me>"
            ),
        }
        # when
        result = pypi.PyPiProjectAuthor.create_list_from_info(info)
        # then
        self.assertEqual(len(result), 3)

        obj = result[0]
        self.assertEqual(obj.name, "Erik Kalkoken")
        self.assertEqual(obj.email, "kalkoken87@gmail.com")

        obj = result[1]
        self.assertEqual(obj.name, "Peter Pfeufer")
        self.assertEqual(obj.email, "develop@ppfeufer.de")

        obj = result[2]
        self.assertEqual(obj.name, "Rebecca Murphy")
        self.assertEqual(obj.email, "rebecca@rcmurphy.me")

    def test_should_create_from_new_variant_3(self):
        # given
        info = {"author": "", "author_email": "kalkoken87@gmail.com"}
        # when
        result = pypi.PyPiProjectAuthor.create_list_from_info(info)
        # then
        self.assertEqual(len(result), 1)
        obj = result[0]
        self.assertEqual(obj.name, "kalkoken87")
        self.assertEqual(obj.email, "kalkoken87@gmail.com")

    def test_should_create_from_new_variant_4(self):
        # given
        info = {"author": "", "author_email": ""}
        # when
        result = pypi.PyPiProjectAuthor.create_list_from_info(info)
        # then
        self.assertListEqual(result, [])

    def test_should_map_author_name_old_variant(self):
        # given
        info = {"author": "erik", "author_email": "kalkoken87@gmail.com"}
        # when
        result = pypi.PyPiProjectAuthor.create_list_from_info(info)
        # then
        obj = result[0]
        self.assertEqual(obj.name, "Erik Kalkoken")
        self.assertEqual(obj.email, "kalkoken87@gmail.com")

    def test_should_map_author_name_new_variant(self):
        # given
        info = {"author": "", "author_email": "erik <kalkoken87@gmail.com>"}
        # when
        result = pypi.PyPiProjectAuthor.create_list_from_info(info)
        # then
        obj = result[0]
        self.assertEqual(obj.name, "Erik Kalkoken")
        self.assertEqual(obj.email, "kalkoken87@gmail.com")

    def test_should_handle_null_email(self):
        # given
        info = {"author": "Erik Kalkoken", "author_email": None}
        # when
        result = pypi.PyPiProjectAuthor.create_list_from_info(info)
        # then
        obj = result[0]
        self.assertEqual(obj.name, "Erik Kalkoken")
        self.assertEqual(obj.email, "")

    def test_should_handle_missing_author_and_email(self):
        info = {"author": None, "author_email": None}

        result = pypi.PyPiProjectAuthor.create_list_from_info(info)

        self.assertListEqual(result, [])


class TestPyPiProjectInfo_CreateFromPypiInfo(TestCase):
    def test_should_create_from_variant_a_info(self):
        # given
        info = pypi_projects["variant_a"]["info"]
        # when
        result = pypi.PypiProjectInfo.create_from_pypi_info(info, None, None)
        # then
        self.assertEqual(
            result.authors,
            [pypi.PyPiProjectAuthor("Erik Kalkoken", "kalkoken87@gmail.com")],
        )
        self.assertEqual(result.description, "description placeholder")
        self.assertEqual(result.description_content_type, "text/markdown")
        self.assertIsNone(result.first_published)
        self.assertEqual(
            result.homepage_url, "https://gitlab.com/ErikKalkoken/aa-structures"
        )
        self.assertEqual(result.license, "MIT License")
        self.assertEqual(result.name, "aa-structures")
        self.assertListEqual(
            result.requirements,
            [
                "allianceauth (>=2.9)",
                "django-eveuniverse (>=0.16)",
                "allianceauth-app-utils (>=1.13)",
            ],
        )
        self.assertEqual(
            result.summary, "App for managing Eve Online structures with Alliance Auth"
        )
        self.assertEqual(result.version, "1.12.0")

    def test_should_create_from_variant_b_info(self):
        # given
        info = pypi_projects["variant_b"]["info"]
        # when
        result = pypi.PypiProjectInfo.create_from_pypi_info(info, None, None)
        # then
        self.assertEqual(
            result.authors,
            [pypi.PyPiProjectAuthor("Erik Kalkoken", "kalkoken87@gmail.com")],
        )
        self.assertEqual(result.description, "description placeholder")
        self.assertEqual(result.description_content_type, "text/markdown")
        self.assertIsNone(result.first_published)
        self.assertEqual(
            result.homepage_url, "https://gitlab.com/ErikKalkoken/aa-structures"
        )
        self.assertIsNone(result.last_published)
        self.assertEqual(result.license, "MIT License")
        self.assertEqual(result.name, "aa-structures")
        self.assertListEqual(
            result.requirements,
            [
                "allianceauth-app-utils>=1.22",
                "allianceauth>=3.0",
                "dhooks-lite>=1.0",
                "django-eveuniverse>=1.5.2",
                "django-multiselectfield",
                "django-navhelper",
                "pytz!=2022.2",
                "redis-simple-mq>=1.0",
                "humanize>=4.7",
            ],
        )
        self.assertEqual(
            result.summary, "App for managing Eve Online structures with Alliance Auth."
        )
        self.assertEqual(result.version, "2.7.0")
        self.assertListEqual(
            result.classifiers,
            [
                "Environment :: Web Environment",
                "Framework :: Django",
                "Framework :: Django :: 4.0",
                "Intended Audience :: End Users/Desktop",
                "License :: OSI Approved :: MIT License",
                "Operating System :: OS Independent",
                "Programming Language :: Python",
                "Programming Language :: Python :: 3.10",
                "Programming Language :: Python :: 3.11",
                "Programming Language :: Python :: 3.8",
                "Programming Language :: Python :: 3.9",
                "Topic :: Internet :: WWW/HTTP",
                "Topic :: Internet :: WWW/HTTP :: Dynamic Content",
            ],
        )

    def test_can_handle_null_summary(self):
        # given
        info = deepcopy(pypi_projects["variant_a"]["info"])
        info["summary"] = None
        # when
        result = pypi.PypiProjectInfo.create_from_pypi_info(info, None, None)
        # then
        self.assertEqual(result.summary, "")

    def test_can_handle_missing_urls(self):
        info = deepcopy(pypi_projects["variant_a"]["info"])
        info["home_page"] = None
        info["project_urls"] = None

        result = pypi.PypiProjectInfo.create_from_pypi_info(info, None, None)

        self.assertEqual(result.homepage_url, "")


class TestPyPiProjectInfo_ExtractLicenseFromPypiInfo(TestCase):
    def test_should_extract_license_from_info(self):
        # given
        info = pypi_projects["variant_a"]["info"]
        # when
        result = pypi.PypiProjectInfo.extract_license_from_pypi_info(info)
        # then
        self.assertEqual(result, "MIT License")

    def test_should_extract_license_from_info_when_empty_1(self):
        # given
        info = {"classifiers": []}
        # when
        result = pypi.PypiProjectInfo.extract_license_from_pypi_info(info)
        # then
        self.assertEqual(result, "")

    def test_should_extract_license_from_info_when_empty_2(self):
        # given
        info = {"classifiers": None}
        # when
        result = pypi.PypiProjectInfo.extract_license_from_pypi_info(info)
        # then
        self.assertEqual(result, "")

    def test_should_extract_license_variants(self):
        # given
        cases = [
            (
                1,
                "License :: OSI Approved :: MIT License",
                "MIT License",
            ),
            (
                2,
                "License :: OSI Approved :: GNU General Public License v3 (GPLv3)",
                "GPLv3",
            ),
        ]
        for num, classifier, expected in cases:
            with self.subTest(num=num):
                # when
                info = {"classifiers": [classifier]}
                result = pypi.PypiProjectInfo.extract_license_from_pypi_info(info)
                # then
                self.assertEqual(result, expected)


class TestPyPi_ProjectInfo(NoSocketsTestCase):
    @pook.on
    def test_should_return_infos_for_variant_a(self):
        # given
        pook.get(
            "https://pypi.org/pypi/dummy/json",
            reply=HTTPStatus.OK,
            response_json=pypi_projects["variant_a"],
        )

        # when
        result = pypi.project_info("dummy")

        # then
        self.assertEqual(
            result.first_published, dt.datetime(2020, 2, 12, 14, 18, 24, tzinfo=utc)
        )
        self.assertEqual(
            result.last_published, dt.datetime(2021, 5, 22, 16, 31, 12, tzinfo=utc)
        )

    @pook.on
    def test_should_return_infos_for_variant_b(self):
        # given
        pook.get(
            "https://pypi.org/pypi/dummy/json",
            reply=HTTPStatus.OK,
            response_json=pypi_projects["variant_b"],
        )

        # when
        result = pypi.project_info("dummy")

        # then
        self.assertEqual(
            result.first_published, dt.datetime(2020, 2, 12, 14, 18, 24, tzinfo=utc)
        )
        self.assertEqual(
            result.last_published, dt.datetime(2023, 11, 16, 0, 40, tzinfo=utc)
        )

    def test_should_convert_markdown_to_html(self):
        # when
        result = pypi.markdown_to_html(
            "# Structures\n![picture](https://www.example.com/dog.jpg)"
        )
        # then
        root = lxml.html.fragment_fromstring(result, create_parent="div")
        self.assertEqual(root.findtext("h1").strip(), "Structures")
        img = root.find("p/img")
        self.assertEqual(img.get("src"), "https://www.example.com/dog.jpg")
        self.assertEqual(img.get("alt"), "picture")

    def test_should_return_empty_html_for_empty_markdown(self):
        for markdown_text in ["", "\n", "   "]:
            with self.subTest(markdown_text=markdown_text):
                # when
                result = pypi.markdown_to_html(markdown_text)
                # then
                self.assertEqual(result, "")

    def test_should_keep_language_of_code_blocks(self):
        # app_detail.html converts these blocks for highlight.js
        # when
        result = pypi.markdown_to_html(
            "```python\nif a < b:\n    pass\n```\n\n```\nplain\n```\n"
        )
        # then
        root = lxml.html.fragment_fromstring(result, create_parent="div")
        blocks = root.findall("pre")
        self.assertEqual(len(blocks), 2)
        self.assertEqual(blocks[0].get("lang"), "python")
        self.assertEqual(blocks[0].text_content(), "if a < b:\n    pass\n")
        self.assertEqual(blocks[1].findtext("code"), "plain\n")

    def test_should_keep_markup_in_raw_pre_blocks(self):
        # when
        result = pypi.markdown_to_html(
            '<pre><b>Note</b> see <a href="https://x.org">docs</a></pre>\n'
        )
        # then
        root = lxml.html.fragment_fromstring(result, create_parent="div")
        pre = root.find("pre")
        self.assertEqual(pre.findtext("b"), "Note")
        self.assertEqual(pre.find("a").get("href"), "https://x.org")
        self.assertIsNone(pre.find("code"))

    def test_should_keep_escaped_markup_escaped(self):
        cases = {
            "after comment": "<!-- c -->&lt;img src=x onerror=alert(1)&gt;\n",
            "inside removed tag": "<foo>\n&lt;img src=x onerror=alert(1)&gt;\n</foo>\n",
        }
        for name, markdown_text in cases.items():
            with self.subTest(name):
                # when
                result = pypi.markdown_to_html(markdown_text)
                # then
                root = lxml.html.fragment_fromstring(result, create_parent="div")
                self.assertEqual(list(root.iter("img")), [])
                self.assertIn("<img src=x onerror=alert(1)>", root.text_content())

    def test_should_convert_unknown_text_to_escaped_html(self):
        # when
        result = pypi.unknown_to_html("first <b>line</b>\nsecond line")
        # then
        self.assertEqual(result, "first &lt;b&gt;line&lt;/b&gt;<br>second line")

    def test_should_remove_script_tags(self):
        # when
        result = pypi.markdown_to_html("Hello\n\n<script>evil()</script>\n")
        # then
        root = lxml.html.fragment_fromstring(result, create_parent="div")
        self.assertEqual(list(root.iter("script")), [])
        self.assertNotIn("<script", result)

    def test_should_remove_event_handler_attributes(self):
        # when
        result = pypi.markdown_to_html(
            '<div onclick="evil()">\n\n'
            '<img src="https://www.example.com/dog.jpg" onerror="evil()">\n\n'
            "</div>\n"
        )
        # then
        root = lxml.html.fragment_fromstring(result, create_parent="div")
        for element in root.iter():
            for name in element.attrib:
                self.assertFalse(
                    name.lower().startswith("on"),
                    f"<{element.tag}> has attribute {name}",
                )

    def test_should_remove_javascript_links(self):
        # when
        result = pypi.markdown_to_html(
            '[markdown](javascript:evil())\n\n<a href="javascript:evil()">html</a>\n'
        )
        # then
        root = lxml.html.fragment_fromstring(result, create_parent="div")
        for element in root.iter("a"):
            href = element.get("href") or ""
            self.assertFalse(
                href.strip().lower().startswith("javascript:"),
                f"link has href {href}",
            )

    def test_should_render_html_blocks_with_markdown_inside(self):
        # given a header like in the README of aa-structures
        markdown_text = (
            '<div align="center">\n'
            "\n"
            "# Structures\n"
            "\n"
            "[![release](https://img.shields.io/pypi/v/aa-structures)]"
            "(https://pypi.org/project/aa-structures/)\n"
            "[![python](https://img.shields.io/pypi/pyversions/aa-structures)]"
            "(https://pypi.org/project/aa-structures/)\n"
            "\n"
            "</div>\n"
            "\n"
            "First line<br>second line\n"
        )
        # when
        result = pypi.markdown_to_html(markdown_text)
        # then
        self.assertNotIn("&lt;", result)
        root = lxml.html.fragment_fromstring(result, create_parent="div")
        div = root.find("div")
        self.assertIsNotNone(div)
        self.assertEqual(div.get("align"), "center")
        self.assertEqual(div.findtext("h1").strip(), "Structures")
        badges = [img.get("src") for img in div.iter("img")]
        self.assertEqual(
            badges,
            [
                "https://img.shields.io/pypi/v/aa-structures",
                "https://img.shields.io/pypi/pyversions/aa-structures",
            ],
        )
        self.assertEqual(len(list(root.iter("br"))), 1)

    @pook.on
    def test_should_return_all_projects(self):
        # given
        html = """
            <body>
                <a href="#">Alpha</a>
                <a href="#">Bravo</a>
                <a href="#">Charlie</a>
            </body>
        """
        pook.get(
            "https://pypi.org/simple/",
            reply=HTTPStatus.OK,
            response_body=html,
        )

        # when
        result = pypi.projects()
        # then
        self.assertSetEqual(result, {"Alpha", "Bravo", "Charlie"})
