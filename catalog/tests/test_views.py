from django.test import TestCase
from django.urls import reverse
from eve_auth.tools.test_tools import create_fake_user

from .. import views
from ..models import App, Category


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


class TestIndex(TestCase):
    def test_should_redirect_to_list(self):
        # when
        response = self.client.get("/")
        # then
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse("app-list"))
