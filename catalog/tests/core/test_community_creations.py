from http import HTTPStatus
from unittest.mock import patch

import pook
import requests

from django.test import override_settings

from catalog.core import community_creations
from catalog.tests.helpers import NoSocketsTestCase

PACKAGE_PATH = "catalog.core"

md_text = """
# Repos

## Alpha<a name="alpha"></a>
- [colcrunch / fittings](https://gitlab.com/colcrunch/fittings) - abc.
- [Erik Kalkoken / aa-freight](https://gitlab.com/ErikKalkoken/aa-freight.git) - efg

## Bravo<a name="bravo"></a>
- [Erik Kalkoken / aa-moonmining](https://gitlab.com/ErikKalkoken/aa-moonmining) - hij
"""


class TestCommunityCreations(NoSocketsTestCase):
    @pook.on
    def test_should_identify_all_repos(self):
        # given
        pook.get(
            "https://gitlab.com/allianceauth/community-creations/-/raw/master/README.md",
            reply=HTTPStatus.OK,
            response_body=md_text,
        )

        # when
        result = community_creations.repositories()

        # then
        repos = {obj.name: obj for obj in result}
        self.assertSetEqual(
            set(repos.keys()), {"fittings", "aa-freight", "aa-moonmining"}
        )

    @override_settings(BLACKLIST=["aa-freight"])
    @pook.on
    def test_should_ignore_repos_from_blacklist(self):
        # given
        pook.get(
            "https://gitlab.com/allianceauth/community-creations/-/raw/master/README.md",
            reply=HTTPStatus.OK,
            response_body=md_text,
        )

        # when
        result = community_creations.repositories()

        # then
        repos = {obj.name: obj for obj in result}
        self.assertSetEqual(set(repos.keys()), {"fittings", "aa-moonmining"})

    @pook.on
    def test_should_identify_repos_from_supported_hosts_only(self):
        # given
        pook.get(
            "https://gitlab.com/allianceauth/community-creations/-/raw/master/README.md",
            reply=HTTPStatus.OK,
            response_body="""
- [a](https://github.com/alice/on-github)
- [b](https://gitlab.com/alice/on-gitlab)
- [c](https://bitbucket.org/alice/on-bitbucket)
- [d](https://codeberg.org/alice/on-codeberg)
- [e](https://git.example.com/alice/on-other)
- [f](#alpha)
""",
        )

        # when
        with self.assertLogs("catalog.core.community_creations", "INFO") as logs:
            result = community_creations.repositories()

        # then
        self.assertSetEqual(
            {obj.name for obj in result},
            {"on-github", "on-gitlab", "on-bitbucket", "on-codeberg"},
        )
        self.assertEqual(len(logs.output), 1)
        self.assertIn("https://git.example.com/alice/on-other", logs.output[0])


class TestRepoCreateFromUrls(NoSocketsTestCase):
    def test_should_ignore_links_that_are_not_a_repository(self):
        urls = [
            "https://codeberg.org",
            "https://codeberg.org/",
            "https://github.com/alice",
            "https://github.com/alice/",
            "https://github.com/alice/aa-alpha",
            "https://gitlab.com/group/subgroup/aa-bravo/",
        ]

        repos = community_creations._Repo.create_from_urls(urls)

        self.assertEqual([repo.name for repo in repos], ["aa-alpha", "aa-bravo"])


class TestRepoDeclaredName(NoSocketsTestCase):
    @pook.on
    def test_should_return_name_from_project_table(self):
        # given
        pook.get(
            "https://raw.githubusercontent.com/alice/aa-alpha/HEAD/pyproject.toml",
            reply=HTTPStatus.OK,
            response_body='[project]\nname = "alpha"\n',
        )
        repo = community_creations._Repo.create_from_url_parts(
            "https://github.com/alice/aa-alpha"
        )

        # when/then
        self.assertEqual(repo.declared_name(), "alpha")

    @pook.on
    def test_should_return_name_from_poetry_table(self):
        # given
        pook.get(
            "https://raw.githubusercontent.com/alice/aa-alpha/HEAD/pyproject.toml",
            reply=HTTPStatus.OK,
            response_body='[tool.poetry]\nname = "alpha"\n',
        )
        repo = community_creations._Repo.create_from_url_parts(
            "https://github.com/alice/aa-alpha"
        )

        # when/then
        self.assertEqual(repo.declared_name(), "alpha")

    @pook.on
    def test_should_support_different_repo_urls(self):
        cases = [
            (
                "github with .git",
                "https://github.com/alice/aa-alpha.git",
                "https://raw.githubusercontent.com/alice/aa-alpha/HEAD/pyproject.toml",
            ),
            (
                "github with trailing slash",
                "https://github.com/alice/aa-alpha/",
                "https://raw.githubusercontent.com/alice/aa-alpha/HEAD/pyproject.toml",
            ),
            (
                "gitlab",
                "https://gitlab.com/alice/aa-alpha",
                "https://gitlab.com/alice/aa-alpha/-/raw/HEAD/pyproject.toml",
            ),
            (
                "gitlab with subgroup and .git",
                "https://gitlab.com/alice/apps/aa-alpha.git",
                "https://gitlab.com/alice/apps/aa-alpha/-/raw/HEAD/pyproject.toml",
            ),
            (
                "bitbucket",
                "https://bitbucket.org/alice/aa-alpha",
                "https://bitbucket.org/alice/aa-alpha/raw/HEAD/pyproject.toml",
            ),
            (
                "codeberg",
                "https://codeberg.org/alice/aa-alpha",
                "https://codeberg.org/alice/aa-alpha/raw/HEAD/pyproject.toml",
            ),
        ]
        for name, repo_url, file_url in cases:
            with self.subTest(name):
                # given
                pook.get(
                    file_url,
                    reply=HTTPStatus.OK,
                    response_body='[project]\nname = "alpha"\n',
                )
                repo = community_creations._Repo.create_from_url_parts(repo_url)

                # when/then
                self.assertEqual(repo.declared_name(), "alpha")

    @pook.on
    def test_should_return_none_when_file_has_no_usable_name(self):
        cases = [
            ("no name", "[project]\n"),
            ("empty name", '[project]\nname = ""\n'),
            ("name is not a string", "[project]\nname = 5\n"),
            ("project is not a table", 'project = "alpha"\n'),
            ("other tables only", "[tool.ruff]\nline-length = 88\n"),
            ("invalid toml", "this is not toml"),
        ]
        for name, body in cases:
            with self.subTest(name):
                # given
                pook.get(
                    "https://raw.githubusercontent.com/alice/aa-alpha/HEAD/pyproject.toml",
                    reply=HTTPStatus.OK,
                    response_body=body,
                )
                pook.get(
                    "https://raw.githubusercontent.com/alice/aa-alpha/HEAD/setup.py",
                    reply=HTTPStatus.NOT_FOUND,
                )
                repo = community_creations._Repo.create_from_url_parts(
                    "https://github.com/alice/aa-alpha"
                )

                # when/then
                self.assertIsNone(repo.declared_name())

    @pook.on
    def test_should_return_none_when_file_does_not_exist(self):
        # given
        pook.get(
            "https://raw.githubusercontent.com/alice/aa-alpha/HEAD/pyproject.toml",
            reply=HTTPStatus.NOT_FOUND,
        )
        pook.get(
            "https://raw.githubusercontent.com/alice/aa-alpha/HEAD/setup.py",
            reply=HTTPStatus.NOT_FOUND,
        )
        repo = community_creations._Repo.create_from_url_parts(
            "https://github.com/alice/aa-alpha"
        )

        # when/then
        self.assertIsNone(repo.declared_name())

    @patch(PACKAGE_PATH + ".community_creations.requests.get")
    def test_should_raise_error_when_connection_fails(self, mock_get):
        # given
        mock_get.side_effect = requests.exceptions.ConnectionError("no route")
        repo = community_creations._Repo.create_from_url_parts(
            "https://github.com/alice/aa-alpha"
        )

        # when/then
        with self.assertRaisesRegex(community_creations.DownloadError, "no route"):
            repo.declared_name()

    @pook.on
    def test_should_raise_error_when_server_returns_error(self):
        for status in (
            HTTPStatus.FORBIDDEN,
            HTTPStatus.INTERNAL_SERVER_ERROR,
        ):
            with self.subTest(status):
                # given
                pook.get(
                    "https://raw.githubusercontent.com/alice/aa-alpha/HEAD/pyproject.toml",
                    reply=status,
                )
                repo = community_creations._Repo.create_from_url_parts(
                    "https://github.com/alice/aa-alpha"
                )

                # when/then
                with self.assertRaisesRegex(
                    community_creations.DownloadError, str(status.value)
                ) as context:
                    repo.declared_name()
                self.assertNotIsInstance(
                    context.exception, community_creations.RateLimitError
                )

    @pook.on
    def test_should_raise_error_when_rate_limit_is_reached(self):
        # given
        pook.get(
            "https://raw.githubusercontent.com/alice/aa-alpha/HEAD/pyproject.toml",
            reply=HTTPStatus.TOO_MANY_REQUESTS,
        )
        repo = community_creations._Repo.create_from_url_parts(
            "https://github.com/alice/aa-alpha"
        )

        # when/then
        with self.assertRaisesRegex(community_creations.RateLimitError, "429"):
            repo.declared_name()

    @patch(PACKAGE_PATH + ".community_creations.requests.get")
    def test_should_not_download_from_unsupported_host(self, mock_get):
        # given
        repo = community_creations._Repo.create_from_url_parts(
            "https://git.example.com/alice/aa-alpha"
        )

        # when/then
        self.assertIsNone(repo.declared_name())
        mock_get.assert_not_called()

    @pook.on
    def test_should_fall_back_to_setup_py(self):
        cases = [
            ("file missing", HTTPStatus.NOT_FOUND, ""),
            ("no name", HTTPStatus.OK, "[tool.ruff]\nline-length = 88\n"),
            ("invalid toml", HTTPStatus.OK, "this is not toml"),
        ]
        for name, status, body in cases:
            with self.subTest(name):
                # given
                pook.get(
                    "https://raw.githubusercontent.com/alice/aa-alpha/HEAD/pyproject.toml",
                    reply=status,
                    response_body=body,
                )
                pook.get(
                    "https://raw.githubusercontent.com/alice/aa-alpha/HEAD/setup.py",
                    reply=HTTPStatus.OK,
                    response_body='from setuptools import setup\nsetup(name="alpha")\n',
                )
                repo = community_creations._Repo.create_from_url_parts(
                    "https://github.com/alice/aa-alpha"
                )

                # when/then
                self.assertEqual(repo.declared_name(), "alpha")

    @pook.on
    def test_should_prefer_pyproject_over_setup_py(self):
        # given
        pook.get(
            "https://raw.githubusercontent.com/alice/aa-alpha/HEAD/pyproject.toml",
            reply=HTTPStatus.OK,
            response_body='[project]\nname = "alpha"\n',
        )
        setup_py = pook.get(
            "https://raw.githubusercontent.com/alice/aa-alpha/HEAD/setup.py",
            reply=HTTPStatus.OK,
            response_body='setup(name="other")\n',
        )
        repo = community_creations._Repo.create_from_url_parts(
            "https://github.com/alice/aa-alpha"
        )

        # when/then
        self.assertEqual(repo.declared_name(), "alpha")
        self.assertEqual(setup_py.calls, 0)

    @pook.on
    def test_should_log_broken_files_without_traceback(self):
        cases = [
            ("invalid toml", "pyproject.toml", "this is not toml"),
            ("deeply nested toml", "pyproject.toml", "x = " + "[" * 5_000),
            ("huge number in toml", "pyproject.toml", "x = " + "9" * 5_000),
            ("syntax error", "setup.py", "print 'python 2'"),
            ("long line with syntax error", "setup.py", "x x" + " " * 5_000 + "x"),
            ("null byte", "setup.py", "setup(name='alpha')\0"),
            ("long chain of operators", "setup.py", "x = " + "-" * 100_000 + "1"),
            ("long chain of attributes", "setup.py", "x" + ".a" * 100_000),
        ]
        for name, broken_file, body in cases:
            with self.subTest(name):
                # given
                for filename in ("pyproject.toml", "setup.py"):
                    is_broken = filename == broken_file
                    pook.get(
                        f"https://raw.githubusercontent.com/alice/aa-alpha/HEAD/{filename}",
                        reply=HTTPStatus.OK if is_broken else HTTPStatus.NOT_FOUND,
                        response_body=body if is_broken else "",
                    )
                repo = community_creations._Repo.create_from_url_parts(
                    "https://github.com/alice/aa-alpha"
                )

                # when
                with self.assertLogs(
                    "catalog.core.community_creations", "WARNING"
                ) as logs:
                    result = repo.declared_name()

                # then
                self.assertIsNone(result)
                self.assertEqual(len(logs.records), 1)
                message = logs.records[0].getMessage()
                self.assertIn(broken_file, message)
                self.assertLess(len(message), 300)
                self.assertIn("https://github.com/alice/aa-alpha", message)
                self.assertIsNone(logs.records[0].exc_info)

    @pook.on
    def test_should_ignore_files_that_are_too_large(self):
        # given
        padding = "#" * community_creations.MAX_FILE_SIZE
        pook.get(
            "https://raw.githubusercontent.com/alice/aa-alpha/HEAD/pyproject.toml",
            reply=HTTPStatus.OK,
            response_body=f'[project]\nname = "alpha"\n{padding}',
        )
        pook.get(
            "https://raw.githubusercontent.com/alice/aa-alpha/HEAD/setup.py",
            reply=HTTPStatus.OK,
            response_body=f'setup(name="alpha")\n{padding}',
        )
        repo = community_creations._Repo.create_from_url_parts(
            "https://github.com/alice/aa-alpha"
        )

        # when/then
        self.assertIsNone(repo.declared_name())


class TestNameFromSetupPy(NoSocketsTestCase):
    def test_should_return_name(self):
        cases = [
            ("setup()", 'from setuptools import setup\nsetup(name="alpha")'),
            ("setuptools.setup()", 'import setuptools\nsetuptools.setup(name="alpha")'),
            ("inside if", 'if __name__ == "__main__":\n    setup(name="alpha")'),
            ("other call first", 'log(name="other")\nsetup(name="alpha")'),
        ]
        for name, text in cases:
            with self.subTest(name):
                self.assertEqual(community_creations._name_from_setup_py(text), "alpha")

    def test_should_return_none_when_there_is_no_usable_name(self):
        cases = [
            ("no name", 'setup(version="1.0")'),
            ("empty name", 'setup(name="")'),
            ("name is not a string", "setup(name=5)"),
            ("name computed in code", "setup(name=get_name())"),
            ("no setup call", "x = 1"),
        ]
        for name, text in cases:
            with self.subTest(name):
                self.assertIsNone(community_creations._name_from_setup_py(text))

    def test_should_not_run_the_code(self):
        text = 'raise RuntimeError("code was run")\nsetup(name="alpha")'
        self.assertEqual(community_creations._name_from_setup_py(text), "alpha")
