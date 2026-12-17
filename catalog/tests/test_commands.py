from http import HTTPStatus
from io import StringIO
from unittest.mock import Mock, patch

import pook

from django.core.management import CommandError, call_command
from django.test import TestCase, override_settings
from django.urls import reverse
from eve_auth.tools.test_tools import create_fake_user

from catalog.core import community_creations
from catalog.models import App, DeletedApp

from .testdata.factories import AppFactory, CategoryFactory, PypiProjectInfoFactory


@patch(
    "catalog.management.commands.appdir_run_batch.Command.create_apps_from_community_list",
    lambda *args, **kwargs: None,
)
@patch("catalog.management.commands.appdir_run_batch.App.update_from_pypi")
class TestRunBatch(TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        super().setUpClass()
        user = create_fake_user(1001, "Bruce Wayne")
        CategoryFactory(is_default=True)
        AppFactory(maintainers=[user])
        AppFactory(maintainers=[user])

    def test_should_run_update_of_all_apps(self, App_update_from_pypi):
        # given
        App_update_from_pypi.return_value = None
        # when
        out = StringIO()
        call_command("appdir_run_batch", stdout=out)
        # then
        self.assertEqual(App_update_from_pypi.call_count, 2)
        self.assertGreater(len(out.getvalue()), 0)

    def test_should_run_update_of_all_apps_silently(self, App_update_from_pypi):
        # given
        App_update_from_pypi.return_value = None
        # when
        out = StringIO()
        call_command("appdir_run_batch", "--silent", stdout=out)
        # then
        self.assertEqual(App_update_from_pypi.call_count, 2)
        self.assertEqual(out.getvalue(), "")


@patch("catalog.models.pypi.project_info")
class TestImportPypi(TestCase):
    def test_should_import_new_app_with_default_category(self, pypi_project_info):
        # given
        pypi_project_info.return_value = PypiProjectInfoFactory()
        category = CategoryFactory(is_default=True)
        # when
        call_command("appdir_import_pypi", "dummy", stdout=StringIO())
        # then
        app = App.objects.get(pypi_name="dummy")
        self.assertEqual(app.name, "dummy")
        self.assertEqual(app.category, category)
        self.assertTrue(app.is_verified)

    def test_should_import_multiple_apps_with_default_category(self, pypi_project_info):
        # given
        pypi_project_info.return_value = PypiProjectInfoFactory()
        CategoryFactory(is_default=True)
        # when
        call_command("appdir_import_pypi", "dummy-1", "dummy-2", stdout=StringIO())
        # then
        apps_created = App.objects.values_list("pypi_name", flat=True)
        self.assertSetEqual(set(apps_created), {"dummy-1", "dummy-2"})

    def test_should_import_new_app_with_custom_category(self, pypi_project_info):
        # given
        pypi_project_info.return_value = PypiProjectInfoFactory()
        CategoryFactory(is_default=True)
        category = CategoryFactory(name="custom")
        # when
        call_command(
            "appdir_import_pypi", "dummy", "--category", "custom", stdout=StringIO()
        )
        # then
        app = App.objects.get(pypi_name="dummy")
        self.assertEqual(app.name, "dummy")
        self.assertEqual(app.category, category)
        self.assertTrue(app.is_verified)

    def test_should_abort_when_no_category_defined(self, _):
        # when/then
        with self.assertRaises(CommandError):
            call_command("appdir_import_pypi", "dummy", stdout=StringIO())

    def test_should_skip_apps_that_already_exist(self, pypi_project_info):
        # given
        pypi_project_info.return_value = PypiProjectInfoFactory()
        CategoryFactory(is_default=True)
        AppFactory(pypi_name="dummy", description="do-not-update")
        # when
        call_command("appdir_import_pypi", "dummy", stdout=StringIO())
        # then
        app = App.objects.get(pypi_name="dummy")
        self.assertEqual(app.description, "do-not-update")

    def test_should_import_app_under_normalized_name(self, pypi_project_info):
        pypi_project_info.return_value = PypiProjectInfoFactory()
        CategoryFactory(is_default=True)

        call_command("appdir_import_pypi", "AA_Foo", stdout=StringIO())

        self.assertEqual(App.objects.get().pypi_name, "aa-foo")

    def test_should_skip_existing_apps_with_different_spelling(self, pypi_project_info):
        pypi_project_info.return_value = PypiProjectInfoFactory()
        CategoryFactory(is_default=True)
        AppFactory(pypi_name="aa-foo")
        AppFactory(pypi_name="aa_bar")

        call_command("appdir_import_pypi", "aa_foo", "aa-bar", stdout=StringIO())

        self.assertEqual(App.objects.count(), 2)

    def test_should_skip_app_when_display_name_is_taken(self, pypi_project_info):
        pypi_project_info.return_value = PypiProjectInfoFactory()
        AppFactory(name="aa-foo", pypi_name="other", category__is_default=True)

        out = StringIO()
        call_command("appdir_import_pypi", "aa-foo", "aa-bar", stdout=out)

        apps = App.objects.values_list("pypi_name", flat=True)
        self.assertSetEqual(set(apps), {"other", "aa-bar"})
        self.assertIn("aa-foo: ERROR", out.getvalue())

    def test_should_not_import_invalid_names(self, pypi_project_info):
        pypi_project_info.return_value = PypiProjectInfoFactory()
        CategoryFactory(is_default=True)

        out = StringIO()
        call_command("appdir_import_pypi", "aa-foo/1.0", "aa-bar", stdout=out)

        self.assertEqual(App.objects.get().pypi_name, "aa-bar")
        self.assertIn("aa-foo/1.0: ERROR", out.getvalue())

    def test_should_skip_apps_that_pypi_does_not_know(self, pypi_project_info):
        # given
        pypi_project_info.return_value = None
        CategoryFactory(is_default=True)
        # when
        call_command("appdir_import_pypi", "dummy", stdout=StringIO())
        # then
        self.assertEqual(App.objects.count(), 0)


@patch(
    "catalog.models.pypi.project_info",
    side_effect=lambda _: PypiProjectInfoFactory(),
)
@patch("catalog.management.commands.appdir_run_batch.Command.update_apps_from_pypi")
@patch("catalog.management.commands.appdir_run_batch.pypi")
@patch("catalog.management.commands.appdir_run_batch.community_creations")
@patch("catalog.core.community_creations._Repo.declared_name", lambda _: None)
class TestCreateFromCommunityCreationList(TestCase):
    def test_should_create_new_app_from_community_list(
        self,
        mock_community_creations,
        mock_pypi,
        mock_update_apps_from_pypi,
        mock_project_info,
    ):
        # given
        mock_community_creations.repositories.return_value = [
            community_creations._Repo(
                "gitlab.com", "/ErikKalkoken/aa-freight", "aa-freight"
            )
        ]
        mock_pypi.projects.return_value = {"aa-freight"}
        mock_update_apps_from_pypi.return_value = None
        CategoryFactory(is_default=True)
        # when
        out = StringIO()
        call_command("appdir_run_batch", stdout=out)
        # then
        app_names = set(App.objects.values_list("pypi_name", flat=True))
        self.assertSetEqual(app_names, {"aa-freight"})

    def test_should_create_unknown_app_only_from_community_list(
        self,
        mock_community_creations,
        mock_pypi,
        mock_update_apps_from_pypi,
        mock_project_info,
    ):
        # given
        mock_community_creations.repositories.return_value = [
            community_creations._Repo(
                "gitlab.com", "/ErikKalkoken/aa-freight", "aa-freight"
            ),
            community_creations._Repo(
                "gitlab.com", "/ErikKalkoken/aa-moonmining", "aa-moonmining"
            ),
        ]
        mock_pypi.projects.return_value = {"aa-freight", "aa-moonmining"}
        mock_update_apps_from_pypi.return_value = None
        category = CategoryFactory(is_default=True)
        existing_app = AppFactory(
            name="Dummy", pypi_name="aa-moonmining", category=category
        )
        # when
        out = StringIO()
        call_command("appdir_run_batch", stdout=out)
        # then
        app_names = set(App.objects.values_list("pypi_name", flat=True))
        self.assertSetEqual(app_names, {"aa-freight", "aa-moonmining"})
        existing_app.refresh_from_db()
        self.assertEqual(existing_app.name, "Dummy")

    def test_should_skip_app_when_display_name_is_taken(
        self, mock_community_creations, mock_pypi, *_
    ):
        mock_community_creations.repositories.return_value = [
            community_creations._Repo("github.com", f"/alice/{name}", name)
            for name in ["aa-foo", "aa-bar"]
        ]
        mock_pypi.projects.return_value = {"aa-foo", "aa-bar"}
        AppFactory(name="aa-foo", pypi_name="other", category__is_default=True)

        with self.assertLogs(
            "catalog.management.commands.appdir_run_batch", "WARNING"
        ) as logs:
            call_command("appdir_run_batch", stdout=StringIO())

        app_names = set(App.objects.values_list("pypi_name", flat=True))
        self.assertSetEqual(app_names, {"other", "aa-bar"})
        self.assertEqual(len(logs.output), 1)
        self.assertIn("aa-foo", logs.output[0])


class CommunityListTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        CategoryFactory(is_default=True)

    def run_batch(
        self, mocks, repos: dict[str, str | None], projects: set[str], *args
    ) -> str:
        """Run batch for repos, given as repo name and declared name.

        Returns the console output.
        """
        declared_name, repositories, pypi_projects, *_ = mocks
        declared_name.side_effect = lambda repo: repos[repo.name]
        repositories.return_value = [
            community_creations._Repo("github.com", f"/alice/{name}", name)
            for name in repos
        ]
        pypi_projects.return_value = projects
        out = StringIO()
        call_command("appdir_run_batch", *args, stdout=out)
        return out.getvalue()

    def assert_app_names(self, expected: set[str]):
        names = App.objects.values_list("pypi_name", flat=True)
        self.assertSetEqual(set(names), expected)


@patch(
    "catalog.models.pypi.project_info",
    side_effect=lambda _: PypiProjectInfoFactory(),
)
@patch("catalog.management.commands.appdir_run_batch.Command.update_apps_from_pypi")
@patch("catalog.management.commands.appdir_run_batch.pypi.projects")
@patch("catalog.management.commands.appdir_run_batch.community_creations.repositories")
@patch(
    "catalog.core.community_creations._Repo.declared_name",
    autospec=True,
)
class TestVerifyAppsFromCommunityCreationList(CommunityListTestCase):
    def test_should_verify_app_when_name_was_declared(self, *mocks):
        self.run_batch(mocks, {"alpha-repo": "aa-alpha"}, {"aa-alpha"})

        self.assertTrue(App.objects.get().is_verified)

    def test_should_not_verify_app_when_name_was_guessed(self, *mocks):
        self.run_batch(mocks, {"aa-alpha": None}, {"aa-alpha"})

        self.assertFalse(App.objects.get().is_verified)

    def test_should_not_create_app_when_pypi_data_is_not_available(self, *mocks):
        project_info = mocks[-1]
        project_info.side_effect = None
        project_info.return_value = None

        with self.assertLogs("catalog.management.commands.appdir_run_batch", "WARNING"):
            output = self.run_batch(mocks, {"alpha-repo": "aa-alpha"}, {"aa-alpha"})

        self.assert_app_names(set())
        self.assertIn("No new apps found", output)

    def test_should_continue_when_an_app_can_not_be_created(self, *mocks):
        def add_same_app(_):
            AppFactory(pypi_name="aa-alpha")
            return PypiProjectInfoFactory()

        cases = [
            ("unexpected data", AttributeError),
            ("invalid requirement", [PypiProjectInfoFactory(requirements=["(bad"])]),
            ("app added by a user during the request", add_same_app),
        ]
        project_info = mocks[-1]
        for name, alpha_result in cases:
            with self.subTest(name):
                App.objects.all().delete()
                DeletedApp.objects.all().delete()
                alpha_info = Mock(side_effect=alpha_result)
                project_info.side_effect = lambda name, alpha_info=alpha_info: (
                    alpha_info(name) if name == "aa-alpha" else PypiProjectInfoFactory()
                )

                with self.assertLogs(
                    "catalog.management.commands.appdir_run_batch", "ERROR"
                ) as logs:
                    output = self.run_batch(
                        mocks,
                        {"alpha-repo": "aa-alpha", "bravo-repo": "aa-bravo"},
                        {"aa-alpha", "aa-bravo"},
                    )

                # the user's app is rolled back too, as tests share one connection
                self.assert_app_names({"aa-bravo"})
                self.assertIn("aa-alpha", logs.output[0])
                self.assertIn("Created 1 new apps", output)

    def test_should_not_verify_app_that_already_exists(self, *mocks):
        AppFactory(pypi_name="aa-alpha", is_verified=False)

        self.run_batch(mocks, {"alpha-repo": "aa-alpha"}, {"aa-alpha"})

        self.assertFalse(App.objects.get().is_verified)


@patch(
    "catalog.models.pypi.project_info",
    side_effect=lambda _: PypiProjectInfoFactory(),
)
@patch("catalog.management.commands.appdir_run_batch.Command.update_apps_from_pypi")
@patch("catalog.management.commands.appdir_run_batch.pypi.projects")
@patch("catalog.management.commands.appdir_run_batch.community_creations.repositories")
@patch(
    "catalog.core.community_creations._Repo.declared_name",
    autospec=True,
)
class TestCreateFromCommunityCreationListByDeclaredName(CommunityListTestCase):
    def test_should_create_app_under_declared_name(self, *mocks):
        self.run_batch(
            mocks,
            repos={"allianceauth-secure-groups": "allianceauth-securegroups"},
            projects={"allianceauth-securegroups"},
        )

        self.assert_app_names({"allianceauth-securegroups"})
        self.assertEqual(App.objects.get().name, "allianceauth-securegroups")

    def test_should_match_different_spellings(self, *mocks):
        cases = [
            ("repo name differs", "aa_bb", None, "aa-bb"),
            ("declared name differs", "other", "AA_BB", "aa-bb"),
            ("pypi name differs", "aa-bb", None, "AA.BB"),
        ]
        for name, repo_name, declared_name, project in cases:
            with self.subTest(name):
                App.objects.all().delete()
                DeletedApp.objects.all().delete()
                self.run_batch(mocks, {repo_name: declared_name}, {project})
                self.assert_app_names({"aa-bb"})

    def test_should_create_app_with_working_page_when_pypi_name_has_a_dot(self, *mocks):
        self.run_batch(mocks, {"aa.alpha": None}, {"aa.alpha"})

        app = App.objects.get()
        self.assertEqual(
            app.get_absolute_url(), reverse("app-detail", args=["aa-alpha"])
        )

    def test_should_prefer_declared_name_over_repo_name(self, *mocks):
        self.run_batch(
            mocks,
            {"discord-tools": "allianceauth-discord-tools"},
            {"discord-tools", "allianceauth-discord-tools"},
        )

        self.assert_app_names({"allianceauth-discord-tools"})

    def test_should_not_use_repo_name_when_declared_name_is_not_on_pypi(self, *mocks):
        output = self.run_batch(
            mocks,
            {"discord-tools": "allianceauth-discord-tools"},
            {"discord-tools"},
        )

        self.assert_app_names(set())
        self.assertIn("https://github.com/alice/discord-tools", output)

    @override_settings(BLACKLIST=["aa-blocked"])
    def test_should_read_declared_name_for_new_repos_only(self, *mocks):
        declared_name = mocks[0]
        AppFactory(pypi_name="aa-known")

        self.run_batch(
            mocks,
            {"aa-known": None, "aa_blocked": None, "aa-new": None},
            {"aa-known", "aa-blocked", "aa-new"},
        )

        names = [call.args[0].name for call in declared_name.call_args_list]
        self.assertEqual(names, ["aa-new"])
        self.assert_app_names({"aa-known", "aa-new"})

    def test_should_skip_app_that_already_exists(self, *mocks):
        for pypi_name in ("aa-alpha", "aa_alpha"):
            with self.subTest(pypi_name):
                App.objects.all().delete()
                DeletedApp.objects.all().delete()
                AppFactory(pypi_name=pypi_name)
                self.run_batch(mocks, {"alpha-repo": "aa-alpha"}, {"aa-alpha"})
                self.assert_app_names({pypi_name})

    @override_settings(BLACKLIST=["aa-alpha"])
    def test_should_skip_blacklisted_app(self, *mocks):
        self.run_batch(
            mocks, {"alpha-repo": "aa-alpha", "aa_alpha": None}, {"aa-alpha"}
        )

        self.assert_app_names(set())

    def test_should_skip_deleted_app(self, *mocks):
        cases = [
            ("repo name", "aa-alpha", None),
            ("repo name in different spelling", "AA_Alpha", None),
            ("declared name", "alpha-repo", "aa-alpha"),
            ("declared name in different spelling", "alpha-repo", "AA_Alpha"),
        ]
        DeletedApp.objects.create(pypi_name="aa-alpha")
        for name, repo_name, declared_name in cases:
            with self.subTest(name):
                output = self.run_batch(
                    mocks,
                    {repo_name: declared_name, "aa-bravo": None},
                    {"aa-alpha", "aa-bravo"},
                )
                self.assert_app_names({"aa-bravo"})
                self.assertNotIn("No PyPI project found", output)

    def test_should_not_report_deleted_app_that_is_not_on_pypi(self, *mocks):
        DeletedApp.objects.create(pypi_name="aa-alpha")

        output = self.run_batch(
            mocks, {"alpha-repo": "aa-alpha", "aa-alpha": None}, {"aa-other"}
        )

        self.assert_app_names(set())
        self.assertNotIn("No PyPI project found", output)

    def test_should_not_add_deleted_app_until_its_entry_is_removed(self, *mocks):
        repos, projects = {"alpha-repo": "aa-alpha"}, {"aa-alpha"}
        self.run_batch(mocks, repos, projects)
        App.objects.get().delete()

        self.run_batch(mocks, repos, projects)
        self.assert_app_names(set())

        DeletedApp.objects.get().delete()
        self.run_batch(mocks, repos, projects)
        self.assert_app_names({"aa-alpha"})

    def test_should_skip_app_that_is_not_on_pypi(self, *mocks):
        self.run_batch(
            mocks, {"alpha-repo": "aa-alpha", "bravo-repo": None}, {"aa-other"}
        )

        self.assert_app_names(set())

    def test_should_create_app_once_when_repos_have_same_package(self, *mocks):
        self.run_batch(
            mocks, {"alpha-repo": "aa-alpha", "alpha-fork": "aa-alpha"}, {"aa-alpha"}
        )

        self.assert_app_names({"aa-alpha"})
        project_info = mocks[-1]
        self.assertEqual(project_info.call_count, 1)

    def test_should_keep_app_that_was_added_while_batch_is_running(self, *mocks):
        # given
        declared_name, repositories, pypi_projects, *_, project_info = mocks

        def add_app_and_return_name(repo):
            if repo.name != "alpha-repo":
                return None
            AppFactory(name="Added by user", pypi_name="aa-alpha")
            return "aa-alpha"

        declared_name.side_effect = add_app_and_return_name
        repositories.return_value = [
            community_creations._Repo("github.com", "/alice/alpha-repo", "alpha-repo"),
            community_creations._Repo("github.com", "/alice/aa-bravo", "aa-bravo"),
        ]
        pypi_projects.return_value = {"aa-alpha", "aa-bravo"}

        # when
        out = StringIO()
        call_command("appdir_run_batch", stdout=out)

        # then
        self.assert_app_names({"aa-alpha", "aa-bravo"})
        self.assertEqual(App.objects.get(pypi_name="aa-alpha").name, "Added by user")
        self.assertEqual(project_info.call_count, 1)
        self.assertIn("Created 1 new apps", out.getvalue())

    def test_should_not_add_app_that_was_deleted_while_batch_is_running(self, *mocks):
        # given
        declared_name, repositories, pypi_projects, *_ = mocks

        def add_and_delete_app(_):
            AppFactory(pypi_name="aa-alpha").delete()
            return "aa-alpha"

        declared_name.side_effect = add_and_delete_app
        repositories.return_value = [
            community_creations._Repo("github.com", "/alice/aa-alpha", "aa-alpha")
        ]
        pypi_projects.return_value = {"aa-alpha"}

        # when
        call_command("appdir_run_batch", stdout=StringIO())

        # then
        self.assert_app_names(set())
        self.assertTrue(DeletedApp.objects.filter(pypi_name="aa-alpha").exists())

    def test_should_report_unmatched_repos_and_continue(self, *mocks):
        with self.assertLogs(
            "catalog.management.commands.appdir_run_batch", "INFO"
        ) as logs:
            output = self.run_batch(
                mocks,
                {"no-name": None, "not-on-pypi": "aa-missing", "aa-alpha": None},
                {"aa-alpha"},
            )

        self.assert_app_names({"aa-alpha"})
        for text in (output, "\n".join(logs.output)):
            self.assertIn("https://github.com/alice/no-name", text)
            self.assertIn("https://github.com/alice/not-on-pypi", text)
            self.assertNotIn("https://github.com/alice/aa-alpha", text)

    def test_should_skip_and_report_repos_that_can_not_be_checked(self, *mocks):
        # given
        declared_name, repositories, pypi_projects, *_ = mocks

        def fail_for_alpha(repo):
            if repo.name == "aa-alpha":
                raise community_creations.DownloadError("429 Too Many Requests")

        declared_name.side_effect = fail_for_alpha
        repositories.return_value = [
            community_creations._Repo("github.com", "/alice/aa-alpha", "aa-alpha"),
            community_creations._Repo("github.com", "/alice/aa-bravo", "aa-bravo"),
        ]
        pypi_projects.return_value = {"aa-alpha", "aa-bravo"}

        # when
        out = StringIO()
        with self.assertLogs(
            "catalog.management.commands.appdir_run_batch", "WARNING"
        ) as logs:
            call_command("appdir_run_batch", stdout=out)

        # then
        self.assert_app_names({"aa-bravo"})
        self.assertIn("Could not check 1 repositories", out.getvalue())
        self.assertIn("https://github.com/alice/aa-alpha", out.getvalue())
        self.assertNotIn("No PyPI project found", out.getvalue())
        self.assertEqual(len(logs.records), 1)
        message = logs.records[0].getMessage()
        self.assertIn("https://github.com/alice/aa-alpha", message)
        self.assertIn("429 Too Many Requests", message)
        self.assertIsNone(logs.records[0].exc_info)

    @override_settings(BLACKLIST=["aa-blocked"])
    def test_should_stop_asking_host_when_rate_limit_is_reached(self, *mocks):
        # given
        declared_name, repositories, pypi_projects, *_ = mocks

        def fail_for_gitlab(repo):
            if repo.hostname == "gitlab.com":
                raise community_creations.RateLimitError("429 Too Many Requests")

        declared_name.side_effect = fail_for_gitlab
        AppFactory(pypi_name="aa-known")
        repositories.return_value = [
            community_creations._Repo(hostname, f"/alice/{name}", name)
            for hostname, name in (
                ("gitlab.com", "aa-alpha"),
                ("github.com", "aa-bravo"),
                ("gitlab.com", "aa-charlie"),
                ("gitlab.com", "aa-known"),
                ("gitlab.com", "aa-blocked"),
            )
        ]
        pypi_projects.return_value = {"aa-alpha", "aa-bravo", "aa-charlie"}

        # when
        out = StringIO()
        with self.assertLogs(
            "catalog.management.commands.appdir_run_batch", "WARNING"
        ) as logs:
            call_command("appdir_run_batch", stdout=out)

        # then
        names = [call.args[0].name for call in declared_name.call_args_list]
        self.assertEqual(names, ["aa-alpha", "aa-bravo"])
        self.assert_app_names({"aa-bravo", "aa-known"})
        output = out.getvalue()
        self.assertIn("Could not check 2 repositories", output)
        self.assertIn("https://gitlab.com/alice/aa-alpha", output)
        self.assertIn("https://gitlab.com/alice/aa-charlie", output)
        self.assertEqual(len(logs.records), 1)
        self.assertIn("gitlab.com", logs.records[0].getMessage())

    def test_should_keep_asking_host_after_other_errors(self, *mocks):
        # given
        declared_name, repositories, pypi_projects, *_ = mocks

        def fail_for_alpha(repo):
            if repo.name == "aa-alpha":
                raise community_creations.DownloadError("403 Forbidden")

        declared_name.side_effect = fail_for_alpha
        repositories.return_value = [
            community_creations._Repo("gitlab.com", "/alice/aa-alpha", "aa-alpha"),
            community_creations._Repo("gitlab.com", "/alice/aa-bravo", "aa-bravo"),
        ]
        pypi_projects.return_value = {"aa-alpha", "aa-bravo"}

        # when
        call_command("appdir_run_batch", stdout=StringIO())

        # then
        self.assert_app_names({"aa-bravo"})

    def test_should_only_log_unmatched_repos_when_silent(self, *mocks):
        with self.assertLogs(
            "catalog.management.commands.appdir_run_batch", "INFO"
        ) as logs:
            output = self.run_batch(mocks, {"no-name": None}, set(), "--silent")

        self.assertEqual(output, "")
        self.assertIn("https://github.com/alice/no-name", logs.output[0])


@patch(
    "catalog.models.pypi.project_info",
    side_effect=lambda _: PypiProjectInfoFactory(),
)
@patch("catalog.management.commands.appdir_run_batch.Command.update_apps_from_pypi")
@patch("catalog.management.commands.appdir_run_batch.pypi.projects")
@patch("catalog.management.commands.appdir_run_batch.community_creations.repositories")
@patch(
    "catalog.core.community_creations._Repo.declared_name",
    autospec=True,
)
class TestReportSkippedAppsFromCommunityCreationList(CommunityListTestCase):
    @override_settings(BLACKLIST=["aa-blocked"])
    def test_should_report_number_of_skipped_apps_by_reason(self, *mocks):
        AppFactory(pypi_name="aa-known-1")
        AppFactory(pypi_name="aa-known-2")
        AppFactory(pypi_name="aa-known-3")
        DeletedApp.objects.create(pypi_name="aa-deleted-1")
        DeletedApp.objects.create(pypi_name="aa-deleted-2")

        output = self.run_batch(
            mocks,
            {
                "aa-known-1": None,
                "aa-known-2": None,
                "known-repo": "aa-known-3",
                "aa-deleted-1": None,
                "deleted-repo": "aa-deleted-2",
                "aa-blocked": None,
                "aa-new": None,
            },
            {"aa-new"},
        )

        self.assertIn(
            "Skipped apps: 3 already in the directory, 2 deleted, 1 blacklisted", output
        )

    @override_settings(BLACKLIST=["aa-deleted"])
    def test_should_count_apps_once_and_ignore_new_apps(self, *mocks):
        DeletedApp.objects.create(pypi_name="aa-deleted")

        output = self.run_batch(
            mocks,
            {
                "aa-deleted": None,
                "deleted-fork": "aa-deleted",
                "aa-new": None,
                "new-fork": "aa-new",
            },
            {"aa-new"},
        )

        self.assertIn(
            "Skipped apps: 0 already in the directory, 1 deleted, 0 blacklisted", output
        )

    def test_should_add_app_when_only_its_repo_has_name_of_deleted_app(self, *mocks):
        DeletedApp.objects.create(pypi_name="foo")

        output = self.run_batch(mocks, {"foo": "aa-foo"}, {"foo", "aa-foo"})

        self.assert_app_names({"aa-foo"})
        self.assertIn(
            "Skipped apps: 0 already in the directory, 0 deleted, 0 blacklisted", output
        )

    @override_settings(BLACKLIST=["aa-blocked"])
    def test_should_not_report_existing_or_blacklisted_apps(self, *mocks):
        AppFactory(pypi_name="aa-known")

        with self.assertNoLogs("catalog.management.commands.appdir_run_batch", "INFO"):
            output = self.run_batch(
                mocks,
                {"known-repo": "aa-known", "blocked-repo": "aa-blocked"},
                {"aa-known"},
            )

        self.assertNotIn("known-repo", output)
        self.assertNotIn("blocked-repo", output)

    def test_should_not_report_skipped_apps_when_silent(self, *mocks):
        DeletedApp.objects.create(pypi_name="aa-deleted")

        output = self.run_batch(mocks, {"aa-deleted": None}, set(), "--silent")

        self.assertEqual(output, "")


@patch(
    "catalog.models.pypi.project_info",
    side_effect=lambda _: PypiProjectInfoFactory(),
)
@patch("catalog.management.commands.appdir_run_batch.Command.update_apps_from_pypi")
@patch("catalog.management.commands.appdir_run_batch.pypi.projects")
@patch("catalog.core.community_creations._Repo.declared_name", lambda _: None)
class TestReportBlacklistedAppsFromReadme(CommunityListTestCase):
    @override_settings(BLACKLIST=["aa-blocked"])
    @pook.on
    def test_should_skip_and_count_blacklisted_app(self, pypi_projects, *_):
        # given
        pook.get(
            community_creations.README_URL,
            reply=HTTPStatus.OK,
            response_body="""
- [a](https://gitlab.com/alice/aa-blocked)
- [b](https://gitlab.com/alice/aa-new)
""",
        )
        pypi_projects.return_value = {"aa-blocked", "aa-new"}

        # when
        out = StringIO()
        call_command("appdir_run_batch", stdout=out)

        # then
        self.assert_app_names({"aa-new"})
        self.assertIn("1 blacklisted", out.getvalue())
