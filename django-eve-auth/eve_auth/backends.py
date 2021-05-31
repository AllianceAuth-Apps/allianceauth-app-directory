import logging
import re
from typing import Optional

import requests
from jose import jwt
from jose.exceptions import JOSEError

from django.contrib.auth import get_user_model
from django.contrib.auth.backends import BaseBackend

from .models import UserEveProfile

logger = logging.getLogger(__name__)


class EveSSOBackend(BaseBackend):

    EVE_SSO_JWK_INFOS_URL = "https://login.eveonline.com/oauth/jwks"

    def authenticate(self, request, access_token=None) -> object:
        """Authenticate user with Eve SSO access token."""
        if not access_token:
            return None
        jwt_token = self._validate_eve_jwt(access_token)
        if not jwt_token:
            return None
        User = get_user_model()
        try:
            user = User.objects.get(eve_profile__owner_hash=jwt_token["owner"])
        except User.DoesNotExist:
            user = self.create_user_from_eve_character(
                character_id=self._character_id_from_jwt_token(jwt_token),
                charater_name=jwt_token["name"],
                owner_hash=jwt_token["owner"],
            )
        return user

    @classmethod
    def create_user_from_eve_character(
        cls, character_id: int, charater_name: str, owner_hash: str
    ) -> object:
        """Create new user object with eve profile from an eve character."""
        username = cls._clean_username(charater_name)
        first_name, last_name = cls._first_and_last_name(charater_name)
        user = get_user_model().objects.create(
            username=cls._generate_username(username),
            first_name=first_name,
            last_name=last_name,
        )
        UserEveProfile.objects.create(
            user=user,
            character_id=character_id,
            character_name=charater_name,
            owner_hash=owner_hash,
        )
        return user

    @staticmethod
    def _clean_username(name: str) -> str:
        """Return cleaned name containing only valid character for a username."""
        return re.sub(r"[^\w\d@\.\+-]", "_", name)

    @staticmethod
    def _generate_username(username) -> str:
        """Generate and return unique username from given username."""
        User = get_user_model()
        username_2 = username
        n = 0
        while User.objects.filter(username=username_2).exists():
            n += 1
            username_2 = f"{username}_{n}"
        return username_2

    @staticmethod
    def _first_and_last_name(fullname: str) -> tuple:
        parts = fullname.split(" ")
        last_name = parts.pop()
        first_name = " ".join(parts)
        return first_name, last_name

    @classmethod
    def _validate_eve_jwt(cls, access_token: str) -> Optional[dict]:
        """Validate a JWT token retrieved from the EVE SSO.

        Args:
        - access_token: An encoded JWT token originating from the EVE SSO

        Returns:
        - The contents of the validated JWT token or none if validation failed
        """

        res = requests.get(cls.EVE_SSO_JWK_INFOS_URL)
        try:
            res.raise_for_status()
        except OSError:
            return None
        try:
            data = res.json()
        except ValueError:
            return None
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
        try:
            return jwt.decode(
                access_token,
                jwk_set,
                algorithms=jwk_set["alg"],
                issuer="login.eveonline.com",
            )
        except JOSEError:
            logger.warning("Failed to decode JWT token", exc_info=True)
            return None

    @staticmethod
    def _character_id_from_jwt_token(jwt_token) -> int:
        parts = jwt_token["sub"].split(":")
        if len(parts) == 3 and parts[0] == "CHARACTER" and parts[1] == "EVE":
            return int(parts[2])
        raise ValueError("Token does not relate to an EVE character")

    def get_user(self, user_id):
        User = get_user_model()
        try:
            return User.objects.get(pk=user_id)
        except User.DoesNotExist:
            return None
