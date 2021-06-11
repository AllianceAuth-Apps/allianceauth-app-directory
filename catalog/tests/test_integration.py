from django.urls import reverse
from django_webtest import WebTest
from eve_auth.tools.test_tools import create_fake_user

from ..models import App, Category, Review


class TestReviews(WebTest):
    @classmethod
    def setUpClass(cls) -> None:
        super().setUpClass()
        category = Category.objects.create(verbose_name="Category 1")
        cls.user_1001 = create_fake_user(1001, "Bruce Wayne")
        cls.app_slug = "app-1"
        cls.my_app = App.objects.create(
            name="App 1",
            pypi_name=cls.app_slug,
            category=category,
            created_by=cls.user_1001,
            author="Batman",
            summary="alpha",
            description="omega",
        )
        cls.user_1002 = create_fake_user(1002, "Peter Parker")

    def test_should_create_new_review(self):
        # given
        self.app.set_user(self.user_1002)
        res = self.app.get(reverse("app-detail", args=[self.app_slug]))
        # when
        res = res.click(linkid="btnAddReview")
        form = res.form
        form["summary"] = "Great app"
        form["rating"] = 3
        res = form.submit()
        # then
        self.assertEqual(res.status_code, 302)
        self.assertEqual(res.url, reverse("app-detail", kwargs={"slug": self.app_slug}))
        review = App.objects.get(pypi_name=self.app_slug).reviews.first()
        self.assertEqual(review.summary, "Great app")
        self.assertEqual(review.rating, 3)
        self.assertEqual(review.author, self.user_1002)

    def test_should_delete_app(self):
        # given
        review = Review.objects.create(
            app=self.my_app, author=self.user_1002, summary="summary", rating=3
        )
        self.app.set_user(self.user_1002)
        res = self.app.get(reverse("app-detail", args=[self.app_slug]))
        # when
        res = res.click(linkid="btnDeleteReview")
        form = res.form
        res = form.submit()
        # then
        self.assertEqual(res.status_code, 302)
        self.assertEqual(res.url, reverse("app-detail", kwargs={"slug": self.app_slug}))
        self.assertFalse(Review.objects.filter(pk=review.pk).exists())

    def test_should_not_delete_app(self):
        # given
        review = Review.objects.create(
            app=self.my_app, author=self.user_1002, summary="summary", rating=3
        )
        self.app.set_user(self.user_1002)
        res = self.app.get(reverse("app-detail", args=[self.app_slug]))
        # when
        res = res.click(linkid="btnDeleteReview")
        res = res.click(linkid="btnCancel")
        # then
        self.assertEqual(res.status_code, 200)
        res.mustcontain("App 1")
        self.assertTrue(Review.objects.filter(pk=review.pk).exists())
