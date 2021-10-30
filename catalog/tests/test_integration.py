from pathlib import Path
from unittest.mock import patch

from django.urls import reverse
from django_webtest import WebTest
from eve_auth.tools.test_tools import create_fake_user

from ..models import App, Category, Review, ReviewReply
from ..views import SpecialCategory
from .fixtures.load_pypi import _pypi_info


class TestApps(WebTest):
    @classmethod
    def setUpClass(cls) -> None:
        super().setUpClass()
        cls.category_1 = Category.objects.create(
            verbose_name="Category 1", is_default=True
        )
        cls.category_2 = Category.objects.create(verbose_name="Category 2")
        cls.user = create_fake_user(1001, "Bruce Wayne")

    @patch("catalog.core.pypi.project_info", lambda x: _pypi_info)
    def test_should_create_new_app(self):
        # given
        pypi_name = "app-1"
        self.app.set_user(self.user)
        res = self.app.get(reverse("app-list", args=[SpecialCategory.ALL_APPS]))
        # when
        res = res.click(linkid="btnCreateApp")
        form = res.form
        form["name"] = "My App"
        form["pypi_name"] = pypi_name
        res = form.submit()
        # then
        self.assertEqual(res.status_code, 302)
        self.assertEqual(res.url, reverse("app-detail", kwargs={"slug": pypi_name}))
        self.assertTrue(App.objects.filter(pypi_name=pypi_name).exists())

    @patch("catalog.core.pypi.project_info", lambda x: _pypi_info)
    def test_should_update_app(self):
        # given
        pypi_name = "app-1"
        my_app = App.objects.create(
            name="App 1",
            pypi_name="app-1",
            category=self.category_1,
            author="Batman",
            summary="alpha",
            description="omega",
        )
        my_app.maintainers.add(self.user)
        self.app.set_user(self.user)
        res = self.app.get(reverse("app-detail", args=[pypi_name]))
        # when
        res = res.click(linkid="btnEditApp")
        form = res.form
        form["name"] = "App 2"
        res = form.submit()
        # then
        self.assertEqual(res.status_code, 302)
        self.assertEqual(res.url, reverse("app-detail", kwargs={"slug": pypi_name}))
        my_app = App.objects.get(pypi_name=pypi_name)
        self.assertEqual(my_app.name, "App 2")

    @patch("catalog.core.pypi.project_info", lambda x: _pypi_info)
    def test_should_add_logo_to_app(self):
        # given
        pypi_name = "app-1"
        my_app = App.objects.create(
            name="App 1",
            pypi_name="app-1",
            category=self.category_1,
            author="Batman",
            summary="alpha",
            description="omega",
        )
        my_app.maintainers.add(self.user)
        self.app.set_user(self.user)
        res = self.app.get(reverse("app-detail", args=[pypi_name]))
        # when
        res = res.click(linkid="btnEditApp")
        form = res.form
        file_path = Path(__file__).parent / "fixtures" / "truck.png"
        res = form.submit(upload_files=[("icon", str(file_path))])
        # then
        self.assertEqual(res.status_code, 302)
        self.assertEqual(res.url, reverse("app-detail", kwargs={"slug": pypi_name}))
        my_app = App.objects.get(pypi_name=pypi_name)
        self.assertRegex(my_app.icon.name, r"uploads/truck.*.png")

    @patch("catalog.core.pypi.project_info", lambda x: _pypi_info)
    def test_should_not_add_logo_that_is_too_large(self):
        # given
        pypi_name = "app-1"
        my_app = App.objects.create(
            name="App 1",
            pypi_name="app-1",
            category=self.category_1,
            author="Batman",
            summary="alpha",
            description="omega",
        )
        my_app.maintainers.add(self.user)
        self.app.set_user(self.user)
        res = self.app.get(reverse("app-detail", args=[pypi_name]))
        # when
        res = res.click(linkid="btnEditApp")
        form = res.form
        file_path = Path(__file__).parent / "fixtures" / "large_logo.png"
        res = form.submit(upload_files=[("icon", str(file_path))])
        # then
        self.assertEqual(res.status_code, 200)

    def test_should_delete_app(self):
        # given
        my_app = App.objects.create(
            name="App 1",
            pypi_name="app-1",
            category=self.category_1,
            author="Batman",
            summary="alpha",
            description="omega",
        )
        my_app.maintainers.add(self.user)
        pypi_name = "app-1"
        self.app.set_user(self.user)
        res = self.app.get(reverse("app-detail", args=[pypi_name]))
        # when
        res = res.click(linkid="btnDeleteApp")
        form = res.form
        res = form.submit()
        # then
        self.assertEqual(res.status_code, 302)
        self.assertEqual(res.url, reverse("app-list"))
        self.assertFalse(App.objects.filter(pypi_name=pypi_name).exists())

    def test_should_not_delete_app(self):
        # given
        my_app = App.objects.create(
            name="App 1",
            pypi_name="app-1",
            category=self.category_1,
            author="Batman",
            summary="alpha",
            description="omega",
        )
        my_app.maintainers.add(self.user)
        pypi_name = "app-1"
        self.app.set_user(self.user)
        res = self.app.get(reverse("app-detail", args=[pypi_name]))
        # when
        res = res.click(linkid="btnDeleteApp")
        res = res.click(linkid="btnCancel")
        # then
        self.assertEqual(res.status_code, 200)
        res.mustcontain("App 1")
        self.assertTrue(App.objects.filter(pypi_name=pypi_name).exists())

    def test_should_show_app_detail(self):
        # when
        my_app = App.objects.create(
            name="App 1",
            pypi_name="app-1",
            category=self.category_1,
            author="Batman",
            summary="alpha",
            description="omega",
        )
        my_app.maintainers.add(self.user)
        res = self.app.get(reverse("app-detail", args=["app-1"]))
        # then
        self.assertEqual(res.status_code, 200)
        res.mustcontain("App 1")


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
            author="Batman",
            summary="alpha",
            description="omega",
        )
        cls.my_app.maintainers.add(cls.user_1001)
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
        self.assertEqual(res.url, "/apps/detail/app-1?tab=reviews")
        review = App.objects.get(pypi_name=self.app_slug).reviews.first()
        self.assertEqual(review.summary, "Great app")
        self.assertEqual(review.rating, 3)
        self.assertEqual(review.author, self.user_1002)

    def test_should_delete_review(self):
        # given
        review = Review.objects.create(
            app=self.my_app, author=self.user_1002, summary="summary", rating=3
        )
        self.app.set_user(self.user_1002)
        res = self.app.get(reverse("app-detail", args=[self.app_slug]))
        # when
        res = res.click(linkid=f"btnDeleteReview_{review.pk}")
        form = res.form
        res = form.submit()
        # then
        self.assertEqual(res.status_code, 302)
        self.assertEqual(res.url, "/apps/detail/app-1?tab=reviews")
        self.assertFalse(Review.objects.filter(pk=review.pk).exists())

    def test_should_not_delete_review(self):
        # given
        review = Review.objects.create(
            app=self.my_app, author=self.user_1002, summary="summary", rating=3
        )
        self.app.set_user(self.user_1002)
        res = self.app.get(reverse("app-detail", args=[self.app_slug]))
        # when
        res = res.click(linkid=f"btnDeleteReview_{review.pk}")
        res = res.click(linkid="btnCancel")
        # then
        self.assertEqual(res.status_code, 200)
        res.mustcontain("App 1")
        self.assertTrue(Review.objects.filter(pk=review.pk).exists())


class TestReviewReplies(WebTest):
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
            author="Batman",
            summary="alpha",
            description="omega",
        )
        cls.my_app.maintainers.add(cls.user_1001)
        cls.user_1002 = create_fake_user(1002, "Peter Parker")
        cls.review = Review.objects.create(
            app=cls.my_app, summary="Great App", rating=3, author=cls.user_1002
        )

    def test_should_create_reply(self):
        # given
        self.app.set_user(self.user_1001)
        res = self.app.get(reverse("app-detail", args=[self.app_slug]))
        # when
        res = res.click(linkid=f"btnCreateReply_{self.review.pk}")
        form = res.form
        form["details"] = "Thanks for the review"
        res = form.submit()
        # then
        self.assertEqual(res.status_code, 302)
        self.assertEqual(res.url, reverse("app-detail", kwargs={"slug": self.app_slug}))
        reply = self.review.reply
        self.assertEqual(reply.details, "Thanks for the review")
        self.assertEqual(reply.author, self.user_1001)

    def test_should_delete_reply(self):
        # given
        ReviewReply.objects.create(
            review=self.review, author=self.user_1001, details="xyz"
        )
        self.app.set_user(self.user_1001)
        res = self.app.get(reverse("app-detail", args=[self.app_slug]))
        # when
        res = res.click(linkid=f"btnDeleteReply_{self.review.pk}")
        form = res.form
        res = form.submit()
        # then
        self.assertEqual(res.status_code, 302)
        self.assertEqual(res.url, "/apps/detail/app-1?tab=reviews")
        self.review.refresh_from_db()
        with self.assertRaises(Review.reply.RelatedObjectDoesNotExist):
            self.review.reply

    def test_should_not_delete_review(self):
        # given
        review = Review.objects.create(
            app=self.my_app, author=self.user_1002, summary="summary", rating=3
        )
        self.app.set_user(self.user_1002)
        res = self.app.get(reverse("app-detail", args=[self.app_slug]))
        # when
        res = res.click(linkid=f"btnDeleteReview_{review.pk}")
        res = res.click(linkid="btnCancel")
        # then
        self.assertEqual(res.status_code, 200)
        res.mustcontain("App 1")
        self.assertTrue(Review.objects.filter(pk=review.pk).exists())
