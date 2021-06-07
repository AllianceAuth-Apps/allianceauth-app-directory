from urllib.parse import quote

from django.test import TestCase
from django.urls import reverse
from eve_auth.tools.test_tools import create_fake_user

from .. import views
from ..models import App, Category, Review
from ..views import SpecialCategory


class TestFunctions(TestCase):
    def test_should_return_common_context(self):
        # given
        category_1 = Category.objects.create(verbose_name="Category 1")
        category_2 = Category.objects.create(verbose_name="Category 2")
        user = create_fake_user(1001, "Bruce Wayne")
        App.objects.create(
            name="Dummy 1", pypi_name="dummy_1", category=category_1, created_by=user
        )
        # when
        result = views.common_context("dummy")
        # then
        self.assertIn(category_1, result["categories"])
        self.assertNotIn(category_2, result["categories"])


class TestBasicViews(TestCase):
    def test_should_open_index(self):
        # when
        response = self.client.get(reverse("index"))
        # then
        self.assertEqual(response.status_code, 200)

    def test_should_open_faw(self):
        # when
        response = self.client.get(reverse("faq"))
        # then
        self.assertEqual(response.status_code, 200)


class TestAppListView(TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        super().setUpClass()
        cls.category_1 = Category.objects.create(
            verbose_name="Category 1", is_default=True
        )
        cls.category_2 = Category.objects.create(verbose_name="Category 2")
        cls.user_1001 = create_fake_user(1001, "Bruce Wayne")
        cls.user_1002 = create_fake_user(1002, "Peter Parker")
        cls.app_1 = App.objects.create(
            name="App 1",
            pypi_name="app_1",
            category=cls.category_1,
            created_by=cls.user_1001,
            author="Batman",
            summary="alpha",
            description="omega",
        )
        cls.app_2 = App.objects.create(
            name="App 2",
            pypi_name="app_2",
            category=cls.category_2,
            created_by=cls.user_1002,
            author="Lex Luthor",
            summary="bravo",
            description="tau",
        )
        cls.app_3 = App.objects.create(
            name="App 3",
            pypi_name="app_3",
            category=cls.category_2,
            created_by=cls.user_1002,
            author="Lex Luthor",
            summary="charlie",
            description="psi",
        )
        Review.objects.create(app=cls.app_2, author=cls.user_1001, rating=3)
        Review.objects.create(app=cls.app_3, author=cls.user_1001, rating=4)

    @staticmethod
    def apps_in_response(response) -> set:
        return {
            app.name
            for app in App.objects.all()
            if app.name in response.rendered_content
        }

    def test_should_show_all_apps(self):
        # when
        response = self.client.get(reverse("app-list", args=[SpecialCategory.ALL_APPS]))
        # then
        self.assertEqual(response.status_code, 200)
        self.assertSetEqual(
            self.apps_in_response(response), {"App 1", "App 2", "App 3"}
        )

    def test_should_show_users_apps(self):
        # given
        self.client.force_login(self.user_1001)
        # when
        response = self.client.get(reverse("app-list", args=[SpecialCategory.MY_APPS]))
        # then
        self.assertEqual(response.status_code, 200)
        self.assertSetEqual(self.apps_in_response(response), {"App 1"})

    def test_should_show_top_rated(self):
        # when
        response = self.client.get(
            reverse("app-list", args=[SpecialCategory.TOP_RATED])
        )
        # then
        self.assertEqual(response.status_code, 200)
        self.assertSetEqual(self.apps_in_response(response), {"App 2", "App 3"})

    def test_should_show_apps_with_category(self):
        # when
        response = self.client.get(reverse("app-list", args=[self.category_1.name]))
        # then
        self.assertEqual(response.status_code, 200)
        self.assertSetEqual(self.apps_in_response(response), {"App 1"})

    def test_should_show_apps_with_search_by_name(self):
        # when
        response = self.client.get(reverse("app-list") + "?search=" + quote("App 1"))
        # then
        self.assertEqual(response.status_code, 200)
        self.assertSetEqual(self.apps_in_response(response), {"App 1"})

    def test_should_show_apps_with_search_by_author(self):
        # when
        response = self.client.get(reverse("app-list") + "?search=" + quote("Batman"))
        # then
        self.assertEqual(response.status_code, 200)
        self.assertSetEqual(self.apps_in_response(response), {"App 1"})

    def test_should_show_apps_with_search_by_summary(self):
        # when
        response = self.client.get(reverse("app-list") + "?search=" + quote("alpha"))
        # then
        self.assertEqual(response.status_code, 200)
        self.assertSetEqual(self.apps_in_response(response), {"App 1"})

    def test_should_show_apps_with_search_by_description(self):
        # when
        response = self.client.get(reverse("app-list") + "?search=" + quote("omega"))
        # then
        self.assertEqual(response.status_code, 200)
        self.assertSetEqual(self.apps_in_response(response), {"App 1"})

    def test_should_redirect_to_all_by_default(self):
        # given
        self.client.force_login(self.user_1001)
        # when
        response = self.client.get(reverse("app-list"))
        # then
        self.assertEqual(response.status_code, 302)
        self.assertEqual(
            response.url, reverse("app-list", args=[SpecialCategory.ALL_APPS])
        )


class TestAppCreateView(TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        super().setUpClass()
        cls.category_1 = Category.objects.create(
            verbose_name="Category 1", is_default=True
        )
        cls.category_2 = Category.objects.create(verbose_name="Category 2")
        cls.user = create_fake_user(1001, "Bruce Wayne")

    def test_should_create_new_app_and_show_it(self):
        # given
        self.client.force_login(self.user)
        # when
        response = self.client.post(
            reverse("app-create"),
            {"name": "My App", "pypi_name": "my_app", "category": "1"},
        )
        # then
        app = App.objects.get(name="My App")
        self.assertEqual(response.url, reverse("app-detail", kwargs={"pk": app.pk}))
