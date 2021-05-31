from unittest.mock import patch

import requests_mock

from django.contrib import auth
from django.test import TestCase, override_settings
from django.urls import reverse

from .utils import create_fake_user

MODULE_BACKEND = "eve_auth.backends"
MODULE_VIEWS = "eve_auth.views"

OWNER_HASH = "owner-hash"
OAUTH_TOKEN_URL = "https://login.eveonline.com/v2/oauth/token"

LOGIN_REDIRECT_URL = "/my-login"


def jwt_token(owner_hash):
    return {
        "scp": [],
        "jti": "998e12c7-3241-43c5-8355-2c48822e0a1b",
        "kid": "JWT-Signature-Key",
        "sub": "CHARACTER:EVE:1001",
        "azp": "my3rdpartyclientid",
        "name": "Bruce Wayne",
        "owner": owner_hash,
        "exp": 1534412504,
        "iss": "login.eveonline.com",
    }


@override_settings(LOGIN_REDIRECT_URL=LOGIN_REDIRECT_URL)
class TestCallback(TestCase):
    @requests_mock.Mocker()
    @patch(MODULE_BACKEND + ".EveSSOBackend._validate_eve_jwt")
    def test_should_create_and_login_new_user(
        self, request_mocker, mock_validate_eve_jwt
    ):
        # given
        mock_validate_eve_jwt.return_value = jwt_token(OWNER_HASH)
        request_mocker.register_uri(
            "POST", OAUTH_TOKEN_URL, json={"access_token": "dummy-access-token"}
        )
        session = self.client.session
        session["EVE_SSO_STATE"] = "valid"
        session.save()
        # when
        response = self.client.get(f"{reverse('callback')}?code=12345678&state=valid")
        # then
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, LOGIN_REDIRECT_URL)
        user = auth.get_user(self.client)
        self.assertTrue(user.is_authenticated)
        self.assertEqual(user.first_name, "Bruce")
        self.assertEqual(user.last_name, "Wayne")
        self.assertEqual(user.eve_profile.character_name, "Bruce Wayne")
        self.assertEqual(user.eve_profile.character_id, 1001)
        self.assertEqual(user.eve_profile.owner_hash, OWNER_HASH)

    @requests_mock.Mocker()
    @patch(MODULE_BACKEND + ".EveSSOBackend._validate_eve_jwt")
    def test_should_login_existing_user(self, request_mocker, mock_validate_eve_jwt):
        # given
        mock_validate_eve_jwt.return_value = jwt_token(OWNER_HASH)
        request_mocker.register_uri(
            "POST", OAUTH_TOKEN_URL, json={"access_token": "dummy-access-token"}
        )
        session = self.client.session
        session["EVE_SSO_STATE"] = "valid"
        session.save()
        my_user = create_fake_user(1001, "Bruce Wayne", OWNER_HASH)
        # when
        response = self.client.get(f"{reverse('callback')}?code=12345678&state=valid")
        # then
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, LOGIN_REDIRECT_URL)
        user = auth.get_user(self.client)
        self.assertEqual(my_user, user)
        self.assertTrue(user.is_authenticated)
        self.assertEqual(user.first_name, "Bruce")
        self.assertEqual(user.last_name, "Wayne")
        self.assertEqual(user.eve_profile.character_name, "Bruce Wayne")
        self.assertEqual(user.eve_profile.character_id, 1001)
        self.assertEqual(user.eve_profile.owner_hash, OWNER_HASH)

    @requests_mock.Mocker()
    @patch(MODULE_BACKEND + ".EveSSOBackend._validate_eve_jwt")
    def test_should_create_and_login_new_user_when_owner_has_changed(
        self, request_mocker, mock_validate_eve_jwt
    ):
        # given
        mock_validate_eve_jwt.return_value = jwt_token("new-owner-hash")
        request_mocker.register_uri(
            "POST", OAUTH_TOKEN_URL, json={"access_token": "dummy-access-token"}
        )
        session = self.client.session
        session["EVE_SSO_STATE"] = "valid"
        session.save()
        my_user = create_fake_user(1001, "Bruce Wayne", OWNER_HASH)
        # when
        response = self.client.get(f"{reverse('callback')}?code=12345678&state=valid")
        # then
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, LOGIN_REDIRECT_URL)
        user = auth.get_user(self.client)
        self.assertNotEqual(my_user, user)
        self.assertTrue(user.is_authenticated)
        self.assertEqual(user.first_name, "Bruce")
        self.assertEqual(user.last_name, "Wayne")
        self.assertEqual(user.eve_profile.character_name, "Bruce Wayne")
        self.assertEqual(user.eve_profile.character_id, 1001)
        self.assertEqual(user.eve_profile.owner_hash, "new-owner-hash")

    def test_should_not_login_when_state_does_not_match(self):
        # given
        session = self.client.session
        session["EVE_SSO_STATE"] = "valid"
        session.save()
        # when
        response = self.client.get(f"{reverse('callback')}?code=12345678&state=invalid")
        # then
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, LOGIN_REDIRECT_URL)
        user = auth.get_user(self.client)
        self.assertFalse(user.is_authenticated)

    def test_should_not_login_when_state_key_does_not_exist(self):
        # when
        response = self.client.get(f"{reverse('callback')}?code=12345678&state=valid")
        # then
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, LOGIN_REDIRECT_URL)
        user = auth.get_user(self.client)
        self.assertFalse(user.is_authenticated)

    @requests_mock.Mocker()
    @patch(MODULE_BACKEND + ".EveSSOBackend._validate_eve_jwt")
    def test_should_not_login_when_user_is_deactivate(
        self, request_mocker, mock_validate_eve_jwt
    ):
        # given
        mock_validate_eve_jwt.return_value = jwt_token(OWNER_HASH)
        request_mocker.register_uri(
            "POST", OAUTH_TOKEN_URL, json={"access_token": "dummy-access-token"}
        )
        session = self.client.session
        session["EVE_SSO_STATE"] = "valid"
        session.save()
        my_user = create_fake_user(1001, "Bruce Wayne", OWNER_HASH)
        my_user.is_active = False
        my_user.save()
        # when
        response = self.client.get(f"{reverse('callback')}?code=12345678&state=valid")
        # then
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, LOGIN_REDIRECT_URL)
        user = auth.get_user(self.client)
        self.assertNotEqual(my_user, user)
        self.assertFalse(user.is_authenticated)

    @requests_mock.Mocker()
    @patch(MODULE_BACKEND + ".EveSSOBackend._validate_eve_jwt")
    def test_should_not_login_when_jwt_decode_failed(
        self, request_mocker, mock_validate_eve_jwt
    ):
        # given
        mock_validate_eve_jwt.return_value = None
        request_mocker.register_uri(
            "POST", OAUTH_TOKEN_URL, json={"access_token": "dummy-access-token"}
        )
        session = self.client.session
        session["EVE_SSO_STATE"] = "valid"
        session.save()
        # when
        response = self.client.get(f"{reverse('callback')}?code=12345678&state=valid")
        # then
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, LOGIN_REDIRECT_URL)
        user = auth.get_user(self.client)
        self.assertFalse(user.is_authenticated)


@override_settings(ESI_SSO_CALLBACK_URL="my-redirect-uri", ESI_SSO_CLIENT_ID=12345)
class TestAuthorize(TestCase):
    def test_should_return_valid_eve_sso_url(self):
        # when
        response = self.client.get(reverse("authorize"))
        # then
        expected_url = (
            "https://login.eveonline.com/v2/oauth/authorize/"
            "?response_type=code&redirect_uri=my-redirect-uri&client_id=12345&state="
        )
        self.assertEqual(response.url[: len(expected_url)], expected_url)


@override_settings(ESI_SSO_CALLBACK_URL="my-redirect-uri", ESI_SSO_CLIENT_ID=12345)
class TestLogoutUser(TestCase):
    def test_should_return_valid_eve_sso_url(self):
        # when
        response = self.client.get(reverse("authorize"))
        # then
        expected_url = (
            "https://login.eveonline.com/v2/oauth/authorize/"
            "?response_type=code&redirect_uri=my-redirect-uri&client_id=12345&state="
        )
        self.assertEqual(response.url[: len(expected_url)], expected_url)
