from django.test import TestCase

from ..models import App
from .testdata.factories import create_app, create_category


class TestAppManager(TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        super().setUpClass()
        cls.category = create_category()

    def test_should_update_used_by_1(self):
        # given
        alpha = create_app(name="alpha", category=self.category, requirements=["bravo"])
        bravo = create_app(name="bravo", category=self.category)
        # when
        App.objects.bulk_update_used_by()
        # then
        self.assertIn(alpha, bravo.used_by_apps())

    def test_should_update_used_by_2(self):
        # given
        alpha = create_app(name="alpha", category=self.category)
        bravo = create_app(name="bravo", category=self.category)
        bravo.add_used_by(alpha)
        # when
        App.objects.bulk_update_used_by()
        # then
        self.assertNotIn(alpha, bravo.used_by_apps())
