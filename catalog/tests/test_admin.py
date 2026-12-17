from unittest.mock import patch

from django.contrib.admin.helpers import ACTION_CHECKBOX_NAME
from django.contrib.auth.models import Permission, User
from django.test import TestCase
from django.urls import reverse
from eve_auth.tools.test_tools import create_fake_user

from catalog.models import DeletedApp

from .testdata.factories import AppFactory, AuthorFactory, CategoryFactory


class TestAdminPages(TestCase):
    @classmethod
    def setUpTestData(cls) -> None:
        cls.superuser = User.objects.create(
            username="Superman", is_staff=True, is_superuser=True
        )
        cls.maintainer = create_fake_user(1001, "Bruce Wayne")
        cls.category = CategoryFactory()
        cls.author = AuthorFactory()
        cls.app = AppFactory(authors=[cls.author], maintainers=[cls.maintainer])

    def setUp(self) -> None:
        self.client.force_login(self.superuser)
        return super().setUp()

    def test_should_open_app_changelist(self):
        # when
        response = self.client.get(reverse("admin:catalog_app_changelist"))
        # then
        self.assertEqual(response.status_code, 200)

    def test_should_open_app_change(self):
        # when
        response = self.client.get(
            reverse("admin:catalog_app_change", args=[self.app.id])
        )
        # then
        self.assertEqual(response.status_code, 200)

    def open_app_change_with_requirements(self, requirements):
        app = AppFactory(requirements=requirements)
        return self.client.get(reverse("admin:catalog_app_change", args=[app.id]))

    def test_should_escape_html_in_requirements(self):
        # when
        response = self.open_app_change_with_requirements(
            ['foo; extra == "<img src=x onerror=alert(1)>"']
        )
        # then
        self.assertNotContains(response, "<img src=x")
        self.assertContains(response, "&lt;img src=x onerror=alert(1)&gt;")

    def test_should_show_requirements_with_curly_braces(self):
        # when
        response = self.open_app_change_with_requirements(['foo; extra == "{x}"'])
        # then
        self.assertContains(response, "foo; extra == &quot;{x}&quot;")

    def test_should_show_each_requirement_on_its_own_line(self):
        # when
        response = self.open_app_change_with_requirements(["alpha", "bravo"])
        # then
        self.assertContains(response, "alpha<br>bravo")

    def test_should_show_placeholder_when_no_requirements(self):
        # when
        response = self.open_app_change_with_requirements(None)
        # then
        self.assertContains(response, "(None)")

    def test_should_open_author_changelist(self):
        # when
        response = self.client.get(reverse("admin:catalog_author_changelist"))
        # then
        self.assertEqual(response.status_code, 200)

    def test_should_open_author_details_change(self):
        # when
        response = self.client.get(
            reverse("admin:catalog_author_change", args=[self.author.id])
        )
        # then
        self.assertEqual(response.status_code, 200)

    def test_should_open_category_changelist(self):
        # when
        response = self.client.get(reverse("admin:catalog_category_changelist"))
        # then
        self.assertEqual(response.status_code, 200)

    def test_should_open_category_details_change(self):
        # when
        response = self.client.get(
            reverse("admin:catalog_category_change", args=[self.category.id])
        )
        # then
        self.assertEqual(response.status_code, 200)


class StaffUserMixin:
    def login_staff_user(self, *codenames):
        user = User.objects.create(username="Alfred", is_staff=True)
        permissions = Permission.objects.filter(
            content_type__app_label="catalog", codename__in=codenames
        )
        self.assertEqual(permissions.count(), len(codenames))
        user.user_permissions.set(permissions)
        self.client.force_login(user)


class TestAppAdminConfirmOwnership(StaffUserMixin, TestCase):
    @classmethod
    def setUpTestData(cls) -> None:
        cls.app = AppFactory(is_verified=False)
        cls.changelist_url = reverse("admin:catalog_app_changelist")
        cls.change_url = reverse("admin:catalog_app_change", args=[cls.app.id])

    def submit_confirm_action(self):
        return self.client.post(
            self.changelist_url,
            {"action": "bulk_confirm_apps", ACTION_CHECKBOX_NAME: [self.app.id]},
        )

    def submit_change_form(self):
        """Submit the change form with "is verified" ticked."""
        data = {
            "name": "Changed name",
            "pypi_name": self.app.pypi_name,
            "authors": [obj.pk for obj in self.app.authors.all()],
            "category": self.app.category.pk,
            "maintainers": [obj.pk for obj in self.app.maintainers.all()],
            "is_verified": "on",
        }
        response = self.client.get(self.change_url)
        for inline in response.context["inline_admin_formsets"]:
            prefix = inline.formset.prefix
            data[f"{prefix}-TOTAL_FORMS"] = 0
            data[f"{prefix}-INITIAL_FORMS"] = 0
        return self.client.post(self.change_url, data)

    def test_should_not_offer_confirm_action_without_permission(self):
        # given
        self.login_staff_user("view_app")
        # when
        response = self.client.get(self.changelist_url)
        # then
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "Confirm selected apps")

    def test_should_not_confirm_apps_through_action_without_permission(self):
        # given
        self.login_staff_user("view_app")
        # when
        self.submit_confirm_action()
        # then
        self.app.refresh_from_db()
        self.assertFalse(self.app.is_verified)

    def test_should_confirm_apps_through_action_with_permission(self):
        # given
        self.login_staff_user("view_app", "can_confirm_ownership")
        # when
        self.submit_confirm_action()
        # then
        self.app.refresh_from_db()
        self.assertTrue(self.app.is_verified)

    def test_should_not_confirm_app_through_change_form_without_permission(self):
        # given
        self.login_staff_user("view_app", "change_app")
        # when
        response = self.submit_change_form()
        # then
        self.assertRedirects(response, self.changelist_url)
        self.app.refresh_from_db()
        self.assertEqual(self.app.name, "Changed name")
        self.assertFalse(self.app.is_verified)

    def test_should_confirm_app_through_change_form_with_permission(self):
        # given
        self.login_staff_user("view_app", "change_app", "can_confirm_ownership")
        # when
        response = self.submit_change_form()
        # then
        self.assertRedirects(response, self.changelist_url)
        self.app.refresh_from_db()
        self.assertTrue(self.app.is_verified)


@patch("catalog.managers.AppQuerySet.bulk_update_from_pypi")
class TestAppAdminUpdateFromPypi(StaffUserMixin, TestCase):
    @classmethod
    def setUpTestData(cls) -> None:
        cls.app = AppFactory()
        cls.changelist_url = reverse("admin:catalog_app_changelist")

    def submit_update_action(self):
        return self.client.post(
            self.changelist_url,
            {"action": "update_from_pypi", ACTION_CHECKBOX_NAME: [self.app.id]},
        )

    def test_should_not_update_apps_without_change_permission(self, mock_update):
        # given
        self.login_staff_user("view_app")
        # when
        self.submit_update_action()
        # then
        mock_update.assert_not_called()

    def test_should_update_apps_with_change_permission(self, mock_update):
        # given
        self.login_staff_user("view_app", "change_app")
        # when
        self.submit_update_action()
        # then
        mock_update.assert_called_once_with()


class TestDeletedAppAdmin(StaffUserMixin, TestCase):
    @classmethod
    def setUpTestData(cls) -> None:
        cls.alpha = DeletedApp.objects.create(pypi_name="aa-alpha")
        cls.bravo = DeletedApp.objects.create(pypi_name="aa-bravo")
        cls.changelist_url = reverse("admin:catalog_deletedapp_changelist")

    def setUp(self) -> None:
        self.login_staff_user("view_deletedapp", "delete_deletedapp")

    def assertDeletedApps(self, *pypi_names):
        self.assertCountEqual(
            DeletedApp.objects.values_list("pypi_name", flat=True), pypi_names
        )

    def test_should_list_deleted_apps(self):
        # when
        response = self.client.get(self.changelist_url)
        # then
        self.assertContains(response, "aa-alpha")
        self.assertContains(response, "aa-bravo")
        self.assertContains(response, "column-deleted_on")

    def test_should_find_deleted_app_by_name(self):
        # when
        response = self.client.get(self.changelist_url, {"q": "alpha"})
        # then
        self.assertContains(response, "aa-alpha")
        self.assertNotContains(response, "aa-bravo")

    def test_should_remove_single_entry(self):
        # when
        self.client.post(
            reverse("admin:catalog_deletedapp_delete", args=[self.alpha.pk]),
            {"post": "yes"},
        )
        # then
        self.assertDeletedApps("aa-bravo")

    def test_should_remove_entries_in_bulk(self):
        # when
        self.client.post(
            self.changelist_url,
            {
                "action": "delete_selected",
                ACTION_CHECKBOX_NAME: [self.alpha.pk, self.bravo.pk],
                "post": "yes",
            },
        )
        # then
        self.assertDeletedApps()

    def test_should_not_add_or_change_entries(self):
        # given
        user = User.objects.create(
            username="Superman", is_staff=True, is_superuser=True
        )
        self.client.force_login(user)
        urls = [
            reverse("admin:catalog_deletedapp_add"),
            reverse("admin:catalog_deletedapp_change", args=[self.alpha.pk]),
        ]
        for url in urls:
            with self.subTest(url):
                # when
                response = self.client.post(url, {"pypi_name": "aa-new"})
                # then
                self.assertEqual(response.status_code, 403)
                self.assertDeletedApps("aa-alpha", "aa-bravo")
