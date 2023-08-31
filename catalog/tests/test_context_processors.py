from django.contrib.auth.models import AnonymousUser
from django.test import RequestFactory, TestCase
from django.urls import reverse
from eve_auth.tools.test_tools import create_fake_user

from catalog.context_processors import common_context
from catalog.models import App, Category


class TestContextProcessors(TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        super().setUpClass()
        cls.factory = RequestFactory()

    def test_should_return_common_context_no_login(self):
        # given
        category_1 = Category.objects.create(verbose_name="Category 1")
        category_2 = Category.objects.create(verbose_name="Category 2")
        user = create_fake_user(1001, "Bruce Wayne")
        app = App.objects.create(
            name="Dummy 1", pypi_name="dummy_1", category=category_1
        )
        app.maintainers.add(user)
        request = self.factory.get(reverse("app-list"))
        request.user = AnonymousUser()
        # when
        result = common_context(request)
        # then
        self.assertIn(category_1, result["categories"])
        self.assertNotIn(category_2, result["categories"])

    def test_should_return_common_context_w_login(self):
        # given
        category_1 = Category.objects.create(verbose_name="Category 1")
        category_2 = Category.objects.create(verbose_name="Category 2")
        user = create_fake_user(1001, "Bruce Wayne")
        app = App.objects.create(
            name="Dummy 1", pypi_name="dummy_1", category=category_1
        )
        app.maintainers.add(user)
        app.maintainers.add(user)
        request = self.factory.get(reverse("app-list"))
        request.user = user
        # when
        result = common_context(request)
        # then
        self.assertIn(category_1, result["categories"])
        self.assertNotIn(category_2, result["categories"])
