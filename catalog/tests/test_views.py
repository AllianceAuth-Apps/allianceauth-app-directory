import json
import re
from unittest.mock import patch
from urllib.parse import quote

from django.conf import settings
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from eve_auth.tools.test_tools import create_fake_user

from catalog.models import App, Category, Review, ReviewReply
from catalog.views import AddPageTitleMixin, SpecialCategory

from .testdata.factories import AppFactory, AuthorFactory, CategoryFactory
from .testdata.load_pypi import pypi_info


class TemplateViewStub:
    def get_context_data(self, **kwargs):
        return {}


class MixinDummy1(AddPageTitleMixin, TemplateViewStub):
    page_title = "my-title"


class MixinDummy2(AddPageTitleMixin, TemplateViewStub):
    pass


class TestMixins(TestCase):
    def test_should_add_to_title(self):
        # given
        obj = MixinDummy1()
        # when
        context = obj.get_context_data()
        # then
        self.assertEqual(context["page_title"], "my-title")

    def test_should_add_nothing(self):
        # given
        obj = MixinDummy2()
        # when
        context = obj.get_context_data()
        # then
        self.assertNotIn("page_title", context)


class TestBasicViews(TestCase):
    def test_should_open_index(self):
        # when
        response = self.client.get(reverse("index"))
        # then
        self.assertEqual(response.status_code, 200)

    def test_should_open_faq(self):
        # when
        response = self.client.get(reverse("faq"))
        # then
        self.assertEqual(response.status_code, 200)


class TestAppListView(TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        super().setUpClass()
        cls.category_1 = CategoryFactory(is_default=True)
        cls.category_2 = CategoryFactory()
        cls.user_bruce = create_fake_user(1001, "Bruce Wayne")
        cls.user_peter = create_fake_user(1002, "Peter Parker")
        cls.author_batman = AuthorFactory(name="Batman")
        cls.author_lex = AuthorFactory(name="Lex Luthor")
        cls.app_1 = AppFactory(
            name="App 1",
            pypi_name="app_1",
            category=cls.category_1,
            authors=[cls.author_batman],
            summary="alpha",
            description="omega",
            is_verified=True,
            maintainers=[cls.user_bruce],
        )
        cls.app_2 = AppFactory(
            name="App 2",
            pypi_name="app_2",
            category=cls.category_2,
            authors=[cls.author_lex],
            summary="bravo",
            description="tau",
            is_verified=True,
            maintainers=[cls.user_peter],
        )
        Review.objects.create(app=cls.app_2, author=cls.user_bruce, rating=3)
        cls.app_3 = AppFactory(
            name="App 3",
            pypi_name="app_3",
            category=cls.category_2,
            authors=[cls.author_batman],
            summary="charlie",
            description="psi",
            is_verified=True,
            maintainers=[cls.user_peter],
        )
        Review.objects.create(app=cls.app_3, author=cls.user_bruce, rating=4)
        cls.app_4 = AppFactory(
            name="App 4",
            pypi_name="app_4",
            category=cls.category_2,
            authors=[cls.author_lex],
            summary="delta",
            description="delta x",
            is_verified=False,
            maintainers=[cls.user_peter],
        )

    @staticmethod
    def apps_in_response(response) -> set:
        return {
            app.name
            for app in App.objects.all()
            if app.name in response.rendered_content
        }

    def test_should_show_all_verified_apps(self):
        # when
        response = self.client.get(reverse("app-list", args=[SpecialCategory.ALL_APPS]))
        # then
        self.assertEqual(response.status_code, 200)
        self.assertSetEqual(
            self.apps_in_response(response), {"App 1", "App 2", "App 3"}
        )

    def test_should_show_users_apps_incl_not_verified(self):
        # given
        self.client.force_login(self.user_peter)
        # when
        response = self.client.get(reverse("app-list", args=[SpecialCategory.MY_APPS]))
        # then
        self.assertEqual(response.status_code, 200)
        self.assertSetEqual(
            self.apps_in_response(response), {"App 2", "App 3", "App 4"}
        )

    def test_should_filter_top_rated(self):
        # when
        response = self.client.get(
            reverse("app-list", args=[SpecialCategory.TOP_RATED])
        )
        # then
        self.assertEqual(response.status_code, 200)
        self.assertSetEqual(self.apps_in_response(response), {"App 2", "App 3"})

    def test_should_filter_unverified(self):
        # given
        self.client.force_login(self.user_peter)
        # when
        response = self.client.get(
            reverse("app-list", args=[SpecialCategory.UNVERIFIED])
        )
        # then
        self.assertEqual(response.status_code, 200)
        self.assertSetEqual(self.apps_in_response(response), {"App 4"})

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
        self.assertSetEqual(self.apps_in_response(response), {"App 1", "App 3"})

    def test_should_show_apps_with_search_by_maintainer(self):
        # when
        response = self.client.get(
            reverse("app-list") + "?search=" + quote("Peter Parker")
        )
        # then
        self.assertEqual(response.status_code, 200)
        self.assertSetEqual(self.apps_in_response(response), {"App 2", "App 3"})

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
        self.client.force_login(self.user_bruce)
        # when
        response = self.client.get(reverse("app-list"))
        # then
        self.assertEqual(response.status_code, 302)
        self.assertEqual(
            response.url, reverse("app-list", args=[SpecialCategory.ALL_APPS])
        )

    def test_should_show_empty_list_when_called_with_unknown_category(self):
        # when
        response = self.client.get(reverse("app-list", args=["unknown-category"]))
        # then
        self.assertEqual(response.status_code, 200)
        self.assertSetEqual(self.apps_in_response(response), set())

    def test_should_show_apps_from_maintainers(self):
        # when
        response = self.client.get(
            reverse("app-list") + f"?maintainer={self.user_peter.username}"
        )
        # then
        self.assertEqual(response.status_code, 200)
        self.assertSetEqual(self.apps_in_response(response), {"App 2", "App 3"})

    def test_should_show_apps_from_authors(self):
        # when
        response = self.client.get(
            reverse("app-list") + f"?author={self.author_lex.name}"
        )
        # then
        self.assertEqual(response.status_code, 200)
        self.assertSetEqual(self.apps_in_response(response), {"App 2"})


@patch("catalog.core.pypi.project_info", lambda x: pypi_info)
class TestApps(TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        super().setUpClass()
        cls.category = CategoryFactory(verbose_name="Category", is_default=True)
        cls.user_1001 = create_fake_user(1001, "Bruce Wayne")
        cls.user_1002 = create_fake_user(1002, "Peter Parker")

    def test_should_not_update_app_from_someone_else(self):
        # given
        my_app = AppFactory(
            name="App 1",
            pypi_name="app-1",
            category=self.category,
            summary="alpha",
            description="omega",
        )
        my_app.maintainers.add(self.user_1002)
        self.client.force_login(self.user_1001)
        # when
        res = self.client.post(
            reverse("app-update", args=[my_app.pypi_name]),
            {"name": "App 2", "pypi_name": "app-1", "category": 1},
        )
        # then
        self.assertEqual(res.status_code, 404)
        my_app.refresh_from_db()
        self.assertEqual(my_app.name, "App 1")

    def test_should_not_delete_app_from_someone_else(self):
        # given
        my_app = AppFactory(
            name="App 1",
            pypi_name="app-1",
            category=self.category,
            summary="alpha",
            description="omega",
        )
        my_app.maintainers.add(self.user_1002)
        self.client.force_login(self.user_1001)
        # when
        res = self.client.post(reverse("app-delete", args=[my_app.pypi_name]))
        # then
        self.assertEqual(res.status_code, 404)
        self.assertTrue(App.objects.filter(pypi_name=my_app.pypi_name).exists())


class TestReviews(TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        super().setUpClass()
        category = CategoryFactory(verbose_name="Category")
        cls.user_1001 = create_fake_user(1001, "Bruce Wayne")
        cls.app_slug = "app-1"
        cls.my_app = AppFactory(
            name="App 1",
            pypi_name=cls.app_slug,
            category=category,
            summary="alpha",
            description="omega",
        )
        cls.my_app.maintainers.add(cls.user_1001)
        cls.user_1002 = create_fake_user(1002, "Peter Parker")

    def test_should_not_delete_review_from_someone_else(self):
        # given
        review = Review.objects.create(
            app=self.my_app, author=self.user_1002, summary="summary", rating=3
        )
        self.client.force_login(self.user_1001)
        # when
        res = self.client.post(reverse("review-delete", args=[review.pk]))
        # then
        self.assertEqual(res.status_code, 404)
        self.assertTrue(Review.objects.filter(pk=review.pk).exists())


class TestDependenciesView(TestCase):
    def fetch_context(self):
        res = self.client.get(reverse("dependencies"))
        self.assertEqual(res.status_code, 200)
        return res.context

    def test_should_return_nodes_and_edge_for_required_app(self):
        # given
        category = CategoryFactory(context_style=Category.ContextStyle.SUCCESS)
        app_1 = AppFactory(name="App 1", summary="alpha", category=category)
        app_2 = AppFactory(name="App 2", summary="bravo", category=category)
        app_1.requires.add(app_2)
        # when
        context = self.fetch_context()
        # then
        self.assertCountEqual(
            context["nodes"],
            [
                {
                    "id": app_1.pk,
                    "label": "App 1",
                    "title": "alpha",
                    "group": "success",
                },
                {
                    "id": app_2.pk,
                    "label": "App 2",
                    "title": "bravo",
                    "group": "success",
                },
            ],
        )
        self.assertEqual(context["edges"], [{"from": app_1.pk, "to": app_2.pk}])

    def test_should_return_all_edges_without_duplicate_nodes(self):
        # given
        app_1, app_2, app_3 = AppFactory.create_batch(3)
        app_1.requires.add(app_2, app_3)
        app_2.requires.add(app_3)
        # when
        context = self.fetch_context()
        # then
        self.assertCountEqual(
            [node["id"] for node in context["nodes"]], [app_1.pk, app_2.pk, app_3.pk]
        )
        self.assertCountEqual(
            context["edges"],
            [
                {"from": app_1.pk, "to": app_2.pk},
                {"from": app_1.pk, "to": app_3.pk},
                {"from": app_2.pk, "to": app_3.pk},
            ],
        )

    def test_should_not_include_unrelated_and_unverified_apps(self):
        # given
        app_1, app_2 = AppFactory.create_batch(2)
        app_1.requires.add(app_2)
        AppFactory()  # has no dependencies
        unverified_app = AppFactory(is_verified=False)
        unverified_app.requires.add(app_2)
        # when
        context = self.fetch_context()
        # then
        self.assertCountEqual(
            [node["id"] for node in context["nodes"]], [app_1.pk, app_2.pk]
        )
        self.assertEqual(context["edges"], [{"from": app_1.pk, "to": app_2.pk}])

    def test_should_return_urls_of_apps(self):
        # given
        app_1 = AppFactory(pypi_name="app-1")
        app_2 = AppFactory(pypi_name="app-2")
        app_1.requires.add(app_2)
        # when
        context = self.fetch_context()
        # then
        self.assertEqual(
            context["urls"],
            {
                app_1.pk: reverse("app-detail", args=["app-1"]),
                app_2.pk: reverse("app-detail", args=["app-2"]),
            },
        )

    @override_settings(DEPENDENCIES_HIGHLIGHT_STYLE="danger")
    def test_should_use_highlight_style_from_settings(self):
        self.assertEqual(self.fetch_context()["highlight_style"], "danger")

    @override_settings()
    def test_should_use_default_highlight_style_when_not_set(self):
        del settings.DEPENDENCIES_HIGHLIGHT_STYLE
        self.assertEqual(self.fetch_context()["highlight_style"], "warning")


class TestAppListLastPage(TestCase):
    """Test the address stored for the "Browse apps" link on app pages."""

    def fetch_stored_address(self, url: str) -> str:
        res = self.client.get(url)
        self.assertEqual(res.status_code, 200)
        match = re.search(r"appListLastPage = '(.*)';", res.content.decode())
        self.assertIsNotNone(match)
        return json.loads(f'"{match[1]}"')  # decodes escapes like JavaScript

    def test_should_store_address_with_multiple_parameters(self):
        # given
        AppFactory.create_batch(26, summary="alpha", category=CategoryFactory())
        url = f"{reverse('app-list')}?search=alpha&page=2"
        # when
        result = self.fetch_stored_address(url)
        # then
        self.assertEqual(result, url)

    def test_should_store_address_of_category(self):
        # given
        url = reverse("app-list", args=[SpecialCategory.ALL_APPS])
        # when
        result = self.fetch_stored_address(url)
        # then
        self.assertEqual(result, url)


class TestAppDetailViewReviewButton(TestCase):
    def test_should_not_show_button_for_unverified_app(self):
        # given
        AppFactory(pypi_name="app-1", is_verified=False)
        moderator = create_fake_user(
            1001, "Bruce Wayne", permissions=["catalog.can_confirm_ownership"]
        )
        self.client.force_login(moderator)
        # when
        res = self.client.get(reverse("app-detail", args=["app-1"]))
        # then
        self.assertEqual(res.status_code, 200)
        self.assertNotContains(res, "btnAddReview")

    def test_should_show_button_for_verified_app(self):
        # given
        AppFactory(pypi_name="app-1")
        self.client.force_login(create_fake_user(1001, "Bruce Wayne"))
        # when
        res = self.client.get(reverse("app-detail", args=["app-1"]))
        # then
        self.assertContains(res, "btnAddReview")


class TestAppDetailRequirements(TestCase):
    def test_should_link_to_required_app_when_spelled_differently(self):
        for requirement in ["AA_Foo>=1.0", "aa.foo>=1.0"]:
            with self.subTest(requirement=requirement):
                App.objects.all().delete()
                AppFactory(pypi_name="aa-foo")
                AppFactory(pypi_name="app-1", requirements=[requirement])

                res = self.client.get(reverse("app-detail", args=["app-1"]))

                url = reverse("app-detail", args=["aa-foo"])
                self.assertContains(
                    res, f'<a href="{url}">{requirement}</a>', html=True
                )


class TestReviewCreateView(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.maintainer = create_fake_user(1001, "Bruce Wayne")
        cls.user = create_fake_user(1002, "Peter Parker")
        cls.my_app = AppFactory(pypi_name="app-1", maintainers=[cls.maintainer])
        cls.unverified_app = AppFactory(pypi_name="app-2", is_verified=False)

    def post_review(self, slug: str, **kwargs):
        data = {"summary": "Great app", "details": "x", "rating": 5, **kwargs}
        return self.client.post(reverse("review-create", args=[slug]), data)

    def test_should_open_form_with_ratings(self):
        # given
        self.client.force_login(self.user)
        # when
        res = self.client.get(reverse("review-create", args=["app-1"]))
        # then
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.context["page_title"], "Add review")
        for rating in range(1, 6):
            self.assertContains(res, f'value="{rating}"')

    def test_should_show_error_when_rating_is_missing_or_invalid(self):
        self.client.force_login(self.user)
        for rating in ("", "0", "6", "x"):
            with self.subTest(rating=rating):
                # when
                res = self.post_review("app-1", rating=rating)
                # then
                self.assertEqual(res.status_code, 200)
                self.assertIn("rating", res.context["form"].errors)
                self.assertFalse(Review.objects.exists())

    def test_should_create_review_for_app_in_url(self):
        # given
        self.client.force_login(self.user)
        # when
        res = self.post_review("app-1")
        # then
        self.assertEqual(res.status_code, 302)
        review = Review.objects.get()
        self.assertEqual(res.url, review.get_absolute_url())
        self.assertEqual(review.app, self.my_app)
        self.assertEqual(review.author, self.user)
        self.assertEqual(review.rating, 5)

    def test_should_ignore_app_from_form_data(self):
        # given
        self.client.force_login(self.user)
        # when
        self.post_review("app-1", app=self.unverified_app.pk)
        # then
        self.assertEqual(Review.objects.get().app, self.my_app)

    def test_should_not_review_own_app(self):
        # given
        self.client.force_login(self.maintainer)
        # when
        res = self.post_review("app-1", app=self.my_app.pk)
        # then
        self.assertFalse(Review.objects.exists())
        self.assertEqual(res.status_code, 404)

    def test_should_not_review_unverified_app(self):
        # given
        self.client.force_login(self.user)
        # when
        res = self.post_review("app-2", app=self.unverified_app.pk)
        # then
        self.assertFalse(Review.objects.exists())
        self.assertEqual(res.status_code, 404)

    def test_should_not_review_app_twice(self):
        # given
        Review.objects.create(
            app=self.my_app, author=self.user, summary="first", rating=3
        )
        self.client.force_login(self.user)
        # when
        res = self.post_review("app-1", app=self.my_app.pk)
        # then
        self.assertEqual(res.status_code, 404)
        self.assertEqual(Review.objects.get().summary, "first")

    def test_should_redirect_when_not_logged_in(self):
        # when
        res = self.post_review("app-1", app=self.my_app.pk)
        # then
        url = reverse("review-create", args=["app-1"])
        self.assertRedirects(res, f"{reverse('index')}?next={url}")
        self.assertFalse(Review.objects.exists())


class TestReviewReplyCreateView(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.maintainer = create_fake_user(1001, "Bruce Wayne")
        cls.other_maintainer = create_fake_user(1002, "Peter Parker")
        reviewer = create_fake_user(1003, "Clark Kent")
        my_app = AppFactory(pypi_name="app-1", maintainers=[cls.maintainer])
        other_app = AppFactory(pypi_name="app-2", maintainers=[cls.other_maintainer])
        cls.review = Review.objects.create(
            app=my_app, author=reviewer, summary="summary", rating=3
        )
        cls.other_review = Review.objects.create(
            app=other_app, author=reviewer, summary="summary", rating=3
        )
        cls.url = reverse("review-reply-create", args=[cls.review.pk])

    def test_should_not_open_form_when_not_maintainer(self):
        # given
        self.client.force_login(self.other_maintainer)
        # when
        res = self.client.get(self.url)
        # then
        self.assertEqual(res.status_code, 404)

    def test_should_not_create_reply_when_not_maintainer(self):
        # given
        self.client.force_login(self.other_maintainer)
        # when
        res = self.client.post(self.url, {"details": "x", "review": self.review.pk})
        # then
        self.assertFalse(ReviewReply.objects.exists())
        self.assertEqual(res.status_code, 404)

    def test_should_ignore_review_from_form_data(self):
        # given
        self.client.force_login(self.maintainer)
        # when
        self.client.post(self.url, {"details": "x", "review": self.other_review.pk})
        # then
        reply = ReviewReply.objects.get()
        self.assertEqual(reply.review, self.review)

    def test_should_create_reply_for_review_in_url(self):
        # given
        self.client.force_login(self.maintainer)
        # when
        res = self.client.post(self.url, {"details": "x"})
        # then
        self.assertRedirects(res, self.review.get_absolute_url())
        reply = ReviewReply.objects.get()
        self.assertEqual(reply.review, self.review)
        self.assertEqual(reply.author, self.maintainer)
        self.assertEqual(reply.details, "x")

    def test_should_not_allow_second_reply(self):
        # given
        ReviewReply.objects.create(
            review=self.review, author=self.maintainer, details="first"
        )
        self.client.force_login(self.maintainer)
        for method in ("get", "post"):
            with self.subTest(method=method):
                # when
                res = getattr(self.client, method)(
                    self.url, {"details": "second", "review": self.review.pk}
                )
                # then
                self.assertEqual(ReviewReply.objects.get().details, "first")
                self.assertEqual(res.status_code, 404)

    def test_should_redirect_when_not_logged_in(self):
        # when
        res = self.client.post(self.url, {"details": "x", "review": self.review.pk})
        # then
        self.assertRedirects(res, f"{reverse('index')}?next={self.url}")
        self.assertFalse(ReviewReply.objects.exists())


class TestReviewReplyDeleteView(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.maintainer = create_fake_user(1001, "Bruce Wayne")
        cls.other_maintainer = create_fake_user(1002, "Peter Parker")
        cls.reply_author = create_fake_user(1003, "Clark Kent")
        my_app = AppFactory(pypi_name="app-1", maintainers=[cls.maintainer])
        AppFactory(pypi_name="app-2", maintainers=[cls.other_maintainer])
        review = Review.objects.create(
            app=my_app,
            author=create_fake_user(1004, "Lex Luthor"),
            summary="summary",
            rating=3,
        )
        cls.reply = ReviewReply.objects.create(
            review=review, author=cls.reply_author, details="x"
        )
        cls.url = reverse("review-reply-delete", args=[cls.reply.pk])

    def test_should_delete_reply_by_someone_else_as_maintainer(self):
        # given
        self.client.force_login(self.maintainer)
        # when
        res = self.client.post(self.url)
        # then
        self.assertRedirects(res, self.reply.get_absolute_url())
        self.assertFalse(ReviewReply.objects.exists())

    def test_should_not_delete_own_reply_when_not_maintainer(self):
        # given
        self.client.force_login(self.reply_author)
        # when
        res = self.client.post(self.url)
        # then
        self.assertTrue(ReviewReply.objects.exists())
        self.assertEqual(res.status_code, 404)

    def test_should_not_delete_reply_as_maintainer_of_other_app(self):
        # given
        self.client.force_login(self.other_maintainer)
        # when
        res = self.client.post(self.url)
        # then
        self.assertTrue(ReviewReply.objects.exists())
        self.assertEqual(res.status_code, 404)

    def test_should_show_title_on_confirmation_page(self):
        # given
        self.client.force_login(self.maintainer)
        # when
        res = self.client.get(self.url)
        # then
        self.assertContains(res, "<h2>Delete reply</h2>", html=True)


class TestAppConfirmVerificationView(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = create_fake_user(1001, "Bruce Wayne")
        cls.moderator = create_fake_user(
            1002, "Peter Parker", permissions=["catalog.can_confirm_ownership"]
        )

    def setUp(self):
        self.my_app = AppFactory(pypi_name="app-1", is_verified=False)
        self.url = reverse("app-confirm", args=[self.my_app.pk])

    def assert_is_verified(self, expected: bool):
        self.my_app.refresh_from_db()
        self.assertIs(self.my_app.is_verified, expected)

    def test_should_not_verify_on_get_without_permission(self):
        # given
        self.client.force_login(self.user)
        # when
        res = self.client.get(self.url)
        # then
        self.assert_is_verified(False)
        self.assertEqual(res.status_code, 403)

    def test_should_not_verify_on_get_with_permission(self):
        # given
        self.client.force_login(self.moderator)
        # when
        res = self.client.get(self.url)
        # then
        self.assert_is_verified(False)
        self.assertEqual(res.status_code, 405)

    def test_should_not_verify_on_post_without_permission(self):
        # given
        self.client.force_login(self.user)
        # when
        res = self.client.post(self.url)
        # then
        self.assert_is_verified(False)
        self.assertEqual(res.status_code, 403)

    def test_should_verify_on_post_with_permission(self):
        # given
        self.client.force_login(self.moderator)
        # when
        res = self.client.post(self.url)
        # then
        self.assertRedirects(res, reverse("app-detail", args=["app-1"]))
        self.assert_is_verified(True)

    def test_should_not_verify_without_csrf_token(self):
        # given
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.moderator)
        # when
        res = client.post(self.url)
        # then
        self.assert_is_verified(False)
        self.assertEqual(res.status_code, 403)

    def test_should_redirect_when_not_logged_in(self):
        for method in ("get", "post"):
            with self.subTest(method=method):
                # when
                res = getattr(self.client, method)(self.url)
                # then
                self.assertRedirects(res, f"{reverse('index')}?next={self.url}")
                self.assert_is_verified(False)


class TestExportDataView(TestCase):
    def test_can_run_export_data_view(self):
        # given
        category = CategoryFactory(verbose_name="Category", is_default=True)
        AppFactory(
            name="App 1",
            pypi_name="app-1",
            category=category,
            summary="alpha",
            description="omega",
        )
        user = create_fake_user(1001, "Bruce Wayne")
        user.is_staff = True
        user.save()
        self.client.force_login(user)
        # when
        res = self.client.get(reverse("export-data"))
        # then
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.headers["Content-Type"], "text/csv")
