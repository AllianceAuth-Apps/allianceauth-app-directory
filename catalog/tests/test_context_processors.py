from django.contrib.auth.models import AnonymousUser
from django.test import RequestFactory, TestCase
from django.urls import reverse
from eve_auth.tools.test_tools import create_fake_user

from catalog.context_processors import common_context

from .testdata.factories import create_app, create_category


class TestContextProcessors(TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        super().setUpClass()
        cls.factory = RequestFactory()

    def test_should_return_common_context_no_login(self):
        # given
        category_1 = create_category()
        user = create_fake_user(1001, "Bruce Wayne")
        app = create_app(name="Dummy 1", pypi_name="dummy_1", category=category_1)
        app.maintainers.add(user)
        request = self.factory.get(reverse("app-list"))
        request.user = AnonymousUser()
        # when
        result = common_context(request)
        # then
        self.assertEqual(result["new_apps_count"], 1)

    def test_should_return_common_context_w_login(self):
        # given
        category_1 = create_category()
        user = create_fake_user(1001, "Bruce Wayne")
        app = create_app(name="Dummy 1", pypi_name="dummy_1", category=category_1)
        app.maintainers.add(user)
        app.maintainers.add(user)
        request = self.factory.get(reverse("app-list"))
        request.user = user
        # when
        result = common_context(request)
        # then
        self.assertEqual(result["new_apps_count"], 1)
