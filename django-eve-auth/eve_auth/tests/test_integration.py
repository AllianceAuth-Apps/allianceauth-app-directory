from unittest.mock import patch

import requests_mock

from django.contrib.auth.models import User
from django.contrib.sessions.middleware import SessionMiddleware
from django.test import RequestFactory, TestCase
from django.urls import reverse

from .. import views

MODULE_BACKEND = "eve_auth.backends"
MODULE_VIEWS = "eve_auth.views"


class TestCallback(TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        super().setUpClass()
        cls.factory = RequestFactory()

    def callback(self, state_session="dummy", state_callback="dummy"):
        """Wrap boilerplate for making request to the callback view"""
        request = self.factory.get(
            f"{reverse('callback')}?code=12345678&state={state_callback}"
        )
        middleware = SessionMiddleware()
        middleware.process_request(request)
        request.session["EVE_SSO_STATE"] = state_session
        request.session.save()
        return views.callback(request)

    @requests_mock.Mocker()
    @patch(MODULE_BACKEND + ".EveSSOBackend._validate_eve_jwt")
    def test_should_create_new_user(self, request_mocker, mock_validate_eve_jwt):
        # given
        mock_validate_eve_jwt.return_value = {
            "scp": ["esi-skills.read_skills.v1", "esi-skills.read_skillqueue.v1"],
            "jti": "998e12c7-3241-43c5-8355-2c48822e0a1b",
            "kid": "JWT-Signature-Key",
            "sub": "CHARACTER:EVE:1001",
            "azp": "my3rdpartyclientid",
            "name": "Bruce Wayne",
            "owner": "8PmzCeTKb4VFUDrHLc/AeZXDSWM=",
            "exp": 1534412504,
            "iss": "login.eveonline.com",
        }
        request_mocker.register_uri(
            "POST",
            "https://login.eveonline.com/v2/oauth/token",
            json={"access_token": "dummy-access-token"},
        )
        # when
        response = self.callback()
        # then
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse("app-list"))
        user = User.objects.get(username="Bruce_Wayne")
        self.assertEqual(user.first_name, "Bruce")
        self.assertEqual(user.last_name, "Wayne")
        self.assertEqual(user.eve_profile.character_name, "Bruce Wayne")
        self.assertEqual(user.eve_profile.character_id, 1001)
        self.assertEqual(user.eve_profile.owner_hash, "8PmzCeTKb4VFUDrHLc/AeZXDSWM=")

    # should login existing user

    # should create new user when owner hash changed

    # should generate new unique username when username already exists

    def test_should_return_error_when_state_does_not_match(self):
        # when
        result = self.callback(state_callback="one", state_session="two")
        # then
        self.assertEqual(result.status_code, 403)
