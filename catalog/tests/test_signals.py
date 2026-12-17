from django.contrib.admin.helpers import ACTION_CHECKBOX_NAME
from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from eve_auth.tools.test_tools import create_fake_user

from catalog.models import App, DeletedApp

from .testdata.factories import AppFactory, CategoryFactory


class TestRememberDeletedApps(TestCase):
    def login_superuser(self):
        user = User.objects.create(
            username="Superman", is_staff=True, is_superuser=True
        )
        self.client.force_login(user)

    def assertDeletedApps(self, *pypi_names):
        self.assertCountEqual(
            DeletedApp.objects.values_list("pypi_name", flat=True), pypi_names
        )

    def test_should_remember_app_deleted_by_maintainer(self):
        # given
        maintainer = create_fake_user(1001, "Bruce Wayne")
        AppFactory(pypi_name="app-1", maintainers=[maintainer])
        AppFactory(pypi_name="app-2")
        self.client.force_login(maintainer)
        # when
        self.client.post(reverse("app-delete", args=["app-1"]))
        # then
        self.assertFalse(App.objects.filter(pypi_name="app-1").exists())
        self.assertDeletedApps("app-1")

    def test_should_remember_app_deleted_on_admin_site(self):
        # given
        app = AppFactory(pypi_name="app-1")
        self.login_superuser()
        # when
        self.client.post(
            reverse("admin:catalog_app_delete", args=[app.pk]), {"post": "yes"}
        )
        # then
        self.assertFalse(App.objects.exists())
        self.assertDeletedApps("app-1")

    def test_should_remember_apps_deleted_in_bulk_on_admin_site(self):
        # given
        apps = [AppFactory(pypi_name="app-1"), AppFactory(pypi_name="app-2")]
        self.login_superuser()
        # when
        self.client.post(
            reverse("admin:catalog_app_changelist"),
            {
                "action": "delete_selected",
                ACTION_CHECKBOX_NAME: [app.pk for app in apps],
                "post": "yes",
            },
        )
        # then
        self.assertFalse(App.objects.exists())
        self.assertDeletedApps("app-1", "app-2")

    def test_should_remember_apps_deleted_with_their_category(self):
        # given
        category = CategoryFactory()
        AppFactory(pypi_name="app-1", category=category)
        AppFactory(pypi_name="app-2", category=category)
        # when
        category.delete()
        # then
        self.assertFalse(App.objects.exists())
        self.assertDeletedApps("app-1", "app-2")

    def test_should_remember_name_in_normalized_form(self):
        # given
        app = AppFactory(pypi_name="AA_Dummy")
        # when
        app.delete()
        # then
        self.assertDeletedApps("aa-dummy")

    def test_should_not_fail_when_same_app_is_deleted_twice(self):
        # given
        AppFactory(pypi_name="aa-dummy").delete()
        app = AppFactory(pypi_name="AA_Dummy")
        # when
        app.delete()
        # then
        self.assertFalse(App.objects.exists())
        self.assertDeletedApps("aa-dummy")

    def test_should_remember_duplicate_app_only_when_last_copy_is_deleted(self):
        # given
        app_1 = AppFactory(pypi_name="aa_foo")
        app_2 = AppFactory(pypi_name="aa-foo")
        # when/then
        app_1.delete()
        self.assertDeletedApps()
        app_2.delete()
        self.assertDeletedApps("aa-foo")

    def test_should_remember_duplicate_apps_deleted_together(self):
        # given
        AppFactory(pypi_name="aa_foo")
        AppFactory(pypi_name="aa-foo")
        # when
        App.objects.all().delete()
        # then
        self.assertDeletedApps("aa-foo")
