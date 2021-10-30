from io import StringIO
from unittest.mock import patch

from django.core.management import call_command
from django.test import TestCase
from eve_auth.tools.test_tools import create_fake_user

from ..models import App, Category


@patch("catalog.management.commands.appdir_run_batch.App.update_from_pypi")
class TestRunBatch(TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        super().setUpClass()
        category = Category.objects.create(verbose_name="Test")
        user = create_fake_user(1001, "Bruce Wayne")
        my_app_1 = App.objects.create(
            name="Dummy 1", pypi_name="dummy_1", category=category
        )
        my_app_1.maintainers.add(user)
        my_app_2 = App.objects.create(
            name="Dummy 2", pypi_name="dummy_2", category=category
        )
        my_app_2.maintainers.add(user)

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
