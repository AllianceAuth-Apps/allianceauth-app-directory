import logging
import secrets
import urllib.parse

import requests
from requests.auth import HTTPBasicAuth

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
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
    user = authenticate(access_token=response["access_token"])
    if not user or not user.is_active:
        logger.debug("User authentication failed")
        messages.add_message(request, messages.WARNING, "SSO login failed")
    else:
        login(request, user)
        messages.add_message(request, messages.INFO, f"Logged in as: {user}")
    return redirect("app-list")


def character_id_from_jwt(jwt_data) -> int:
    """Extract character ID from a JWT token and return it."""
    parts = jwt_data["sub"].split(":")
    if parts[0] == "CHARACTER" and parts[1] == "EVE":
        return int(parts[2])
    else:
        raise ValueError("Could not extract character ID from JWT token")


def authorize(request):
    url = "https://login.eveonline.com/v2/oauth/authorize/"
    my_state = secrets.token_urlsafe(16)
    request.session["EVE_SSO_STATE"] = my_state
    query = {
        "response_type": "code",
        "redirect_uri": settings.ESI_SSO_CALLBACK_URL,
        "client_id": settings.ESI_SSO_CLIENT_ID,
        "state": my_state,
    }
    return redirect(f"{url}?{urllib.parse.urlencode(query)}")


def logout_user(request):
    logout(request)
    return redirect("app-list")
