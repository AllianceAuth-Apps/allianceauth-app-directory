import logging
import re

import requests
from jose import jwt

from django.contrib.auth import get_user_model
from django.contrib.auth.backends import BaseBackend

logger = logging.getLogger(__name__)


class EveSSOBackend(BaseBackend):
    def authenticate(self, request, access_token=None):
        if not access_token:
            return None
        jwt_token = self._validate_eve_jwt(access_token)
        username = self._clean_username(jwt_token["name"])
        User = get_user_model()
        try:
            user = User.objects.get(username=username)
        except User.DoesNotExist:
            user = User.objects.create(username=username)
        return user

    @staticmethod
    def _clean_username(name: str) -> str:
        """Return cleaned name containing only valid character for a username."""
        return re.sub(r"[^\w\d@\.\+-]", "_", name)

    @staticmethod
    def _validate_eve_jwt(access_token: str) -> dict:
        """Validate a JWT token retrieved from the EVE SSO.

        Args:
        - access_token: An encoded JWT token originating from the EVE SSO

        Returns:
        - The contents of the validated JWT token if there are no validation errors
        """

        res = requests.get("https://login.eveonline.com/oauth/jwks")
        res.raise_for_status()
        data = res.json()
        try:
            jwk_sets = data["keys"]
        except KeyError as e:
            logger.warning(
                "Something went wrong when retrieving the JWK set. The returned "
                "payload did not have the expected key %s. "
                "Payload returned from the SSO looks like: %s",
                e,
                data,
            )
            return None

        jwk_set = next((item for item in jwk_sets if item["alg"] == "RS256"))
        return jwt.decode(
            access_token,
            jwk_set,
            algorithms=jwk_set["alg"],
            issuer="login.eveonline.com",
        )

    def get_user(self, user_id):
        User = get_user_model()
        try:
            return User.objects.get(pk=user_id)
        except User.DoesNotExist:
            return None
