from eve_auth.tests.utils import create_fake_user

from django.contrib.auth import get_user_model
from django.test import TestCase

from ..templatetags import appdir


class TestRatingStars(TestCase):
    def test_should_return_correct_numbers_1(self):
        # when
        result = appdir.rating_stars(1)
        # then
        self.assertDictEqual(
            result,
            {
                "score": 1.0,
                "full_stars_range": range(1),
                "has_half_star": False,
                "empty_stars_range": range(4),
            },
        )

    def test_should_return_correct_numbers_2(self):
        # when
        result = appdir.rating_stars(3.6)
        # then
        self.assertDictEqual(
            result,
            {
                "score": 3.6,
                "full_stars_range": range(3),
                "has_half_star": True,
                "empty_stars_range": range(1),
            },
        )

    def test_should_return_correct_numbers_3(self):
        # when
        result = appdir.rating_stars(0)
        # then
        self.assertDictEqual(
            result,
            {
                "score": 0.0,
                "full_stars_range": range(0),
                "has_half_star": False,
                "empty_stars_range": range(5),
            },
        )

    def test_should_return_correct_numbers_4(self):
        # when
        result = appdir.rating_stars(5)
        # then
        self.assertDictEqual(
            result,
            {
                "score": 5.0,
                "full_stars_range": range(5),
                "has_half_star": False,
                "empty_stars_range": range(0),
            },
        )

    def test_should_handle_too_high_score(self):
        # when
        result = appdir.rating_stars(10)
        # then
        self.assertDictEqual(
            result,
            {
                "score": 5.0,
                "full_stars_range": range(5),
                "has_half_star": False,
                "empty_stars_range": range(0),
            },
        )

    def test_should_handle_too_small_score(self):
        # when
        result = appdir.rating_stars(-5)
        # then
        self.assertDictEqual(
            result,
            {
                "score": 0.0,
                "full_stars_range": range(0),
                "has_half_star": False,
                "empty_stars_range": range(5),
            },
        )

    def test_should_handle_none(self):
        # when
        result = appdir.rating_stars(None)
        # then
        self.assertIsNone(result)

    def test_should_handle_non_numeric_input(self):
        # when
        result = appdir.rating_stars("wrong")
        # then
        self.assertIsNone(result)


class TestUserIcon(TestCase):
    def test_should_return_portrait_url_for_user(self):
        # given
        user = create_fake_user(1001, "Bruce Wayne")
        # when
        result = appdir.user_icon(user)
        # then
        self.assertDictEqual(
            result,
            {"url": "https://images.evetech.net/characters/1001/portrait?size=32"},
        )

    def test_should_return_portrait_url_for_user_with_size(self):
        # given
        user = create_fake_user(1001, "Bruce Wayne")
        # when
        result = appdir.user_icon(user, 64)
        # then
        self.assertDictEqual(
            result,
            {"url": "https://images.evetech.net/characters/1001/portrait?size=64"},
        )

    def test_should_return_empty_string_for_invalid_input(self):
        # when
        result = appdir.user_icon("invalid")
        # then
        self.assertEqual(result, "")

    def test_should_return_empty_string_when_user_has_not_eve_character(self):
        user = get_user_model().objects.create(username="Dummy user")
        # when
        result = appdir.user_icon(user)
        # then
        self.assertEqual(result, "")


class FakeRequest:
    def __init__(self, path) -> None:
        self.path = path


class TestNavActive(TestCase):
    def test_should_return_active_when_key_in_path(self):
        # given
        context = {"request": FakeRequest(path="alpha")}
        # when
        result = appdir.nav_active(context, "alpha")
        # then
        self.assertEqual(result, "active")

    def test_should_return_empty_string_when_key_not_in_path(self):
        # given
        context = {"request": FakeRequest(path="bravo")}
        # when
        result = appdir.nav_active(context, "alpha")
        # then
        self.assertEqual(result, "")

    def test_should_return_empty_string_when_request_object_is_missing(self):
        # given
        context = {}
        # when
        result = appdir.nav_active(context, "alpha")
        # then
        self.assertEqual(result, "")

    def test_should_return_empty_string_when_request_object_has_no_path(self):
        # given
        context = {"request": "abc"}
        # when
        result = appdir.nav_active(context, "alpha")
        # then
        self.assertEqual(result, "")
