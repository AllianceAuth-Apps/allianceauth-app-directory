# from django.contrib.auth import authenticate, login
import logging
import secrets
import urllib.parse

import requests
from jose import jwt
from jose.exceptions import ExpiredSignatureError, JWTClaimsError, JWTError
from requests.auth import HTTPBasicAuth

from django.conf import settings
from django.http import HttpResponse
from django.shortcuts import redirect

# def sso_login(request, token):
#     user = authenticate(token=token)
#     if user:
#         token.user = user
#         if (
#             Token.objects.exclude(pk=token.pk)
#             .equivalent_to(token)
#             .require_valid()
#             .exists()
#         ):
#             token.delete()
#         else:
#             token.save()
#         if user.is_active:
#             login(request, user)
#             return redirect(
#                 request.POST.get(
#                     "next", request.GET.get("next", "authentication:dashboard")
#                 )
#             )
#         elif not user.email:
#             # Store the new user PK in the session to enable us to identify the registering user in Step 2
#             request.session["registration_uid"] = user.pk
#             # Go to Step 2
#             return redirect("registration_register")

#     messages.error(request, _("Unable to authenticate as the selected character."))
#     return redirect(settings.LOGIN_URL)

logger = logging.getLogger(__name__)


def callback(request):
    if request.GET.get("state") != request.session["EVE_SSO_STATE"]:
        return HttpResponse("WRONG STATE")

    headers = {
        "Content-Type": "application/x-www-form-urlencoded",
        "Host": "login.eveonline.com",
    }
    data = {"grant_type": "authorization_code", "code": request.GET.get("code")}
    r = requests.post(
        "https://login.eveonline.com/v2/oauth/token",
        auth=HTTPBasicAuth(settings.ESI_SSO_CLIENT_ID, settings.ESI_SSO_CLIENT_SECRET),
        headers=headers,
        data=data,
    )
    r.raise_for_status()
    response = r.json()
    jwt_token = validate_eve_jwt(response["access_token"])
    return HttpResponse(f"Logged in as: {jwt_token}")


def validate_eve_jwt(jwt_token):
    """Validate a JWT token retrieved from the EVE SSO.
    Args:
        jwt_token: A JWT token originating from the EVE SSO
    Returns
        dict: The contents of the validated JWT token if there are no
              validation errors
    """

    res = requests.get("https://login.eveonline.com/oauth/jwks")
    res.raise_for_status()
    data = res.json()

    try:
        jwk_sets = data["keys"]
    except KeyError as e:
        logger.warning(
            "Something went wrong when retrieving the JWK set. The returned "
            "payload did not have the expected key %s. Payload returned "
            "from the SSO looks like: %s",
            e,
            data,
        )
        return None

    jwk_set = next((item for item in jwk_sets if item["alg"] == "RS256"))

    try:
        return jwt.decode(
            jwt_token, jwk_set, algorithms=jwk_set["alg"], issuer="login.eveonline.com"
        )
    except ExpiredSignatureError:
        logger.warning("The JWT token has expired")
        return None
    except JWTError as e:
        logger.warning("The JWT signature was invalid: %s", e)
        return None
    except JWTClaimsError as e:
        logger.warning(
            "The issuer claim was not from login.eveonline.com or "
            "https://login.eveonline.com: %s",
            e,
        )
        return None


def login(request):
    url = "https://login.eveonline.com/v2/oauth/authorize/"
    my_state = secrets.token_urlsafe(16)
    request.session["EVE_SSO_STATE"] = my_state
    query = {
        "response_type": "code",
        "redirect_uri": settings.ESI_SSO_CALLBACK_URL,
        "client_id": settings.ESI_SSO_CLIENT_ID,
        # "scope": "publicData",
        "state": my_state,
    }
    return redirect(f"{url}?{urllib.parse.urlencode(query)}")
