from django.test import TestCase
from eve_auth.tools.test_tools import create_fake_user

from ..context_processors import common_context
from ..models import App, Category


class TestContextProcessors(TestCase):
    def test_should_return_common_context(self):
        # given
        category_1 = Category.objects.create(verbose_name="Category 1")
        category_2 = Category.objects.create(verbose_name="Category 2")
        user = create_fake_user(1001, "Bruce Wayne")
        app = App.objects.create(
            name="Dummy 1", pypi_name="dummy_1", category=category_1
        )
        app.maintainers.add(user)
        # when
        result = common_context("dummy")
        # then
        self.assertIn(category_1, result["categories"])
        self.assertNotIn(category_2, result["categories"])
