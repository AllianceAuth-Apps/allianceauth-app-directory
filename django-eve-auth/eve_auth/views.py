import logging
import secrets
import urllib.parse

import requests
from requests.auth import HTTPBasicAuth

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.core.handlers.wsgi import WSGIRequest
from django.http import HttpResponse
from django.shortcuts import redirect

logger = logging.getLogger(__name__)


def authorize(request):
    """Request EVE SSO authorization for logging in a user."""
    url = "https://login.eveonline.com/v2/oauth/authorize/"
    my_state = secrets.token_urlsafe(16)
    request.session["EVE_SSO_STATE"] = my_state
    try:
        query = {
            "response_type": "code",
            "redirect_uri": str(settings.ESI_SSO_CALLBACK_URL),
            "client_id": str(settings.ESI_SSO_CLIENT_ID),
            "state": my_state,
        }
        return redirect(f"{url}?{urllib.parse.urlencode(query)}")
    except KeyError:
        msg = "Settings not properly configured for django-eve-auth!"
        logger.error(msg)
        return HttpResponse(f"ERROR: {msg}")


def callback(request: WSGIRequest):
    """Process callback from EVE SSO and login user.

    Will automatically create new user if required.
    """
    if (
        "EVE_SSO_STATE" not in request.session
        or request.GET.get("state") != request.session["EVE_SSO_STATE"]
    ):
        logger.warning("Called with incorrect state")
        messages.add_message(
            request, messages.ERROR, "Eve SSO login failed. Please try agin."
        )
    else:
        headers = {
            "Content-Type": "application/x-www-form-urlencoded",
            "Host": "login.eveonline.com",
        }
        data = {"grant_type": "authorization_code", "code": request.GET.get("code")}
        r = requests.post(
            "https://login.eveonline.com/v2/oauth/token",
            auth=HTTPBasicAuth(
                settings.ESI_SSO_CLIENT_ID, settings.ESI_SSO_CLIENT_SECRET
            ),
            headers=headers,
            data=data,
        )
        r.raise_for_status()
        response = r.json()
        user = authenticate(access_token=response["access_token"])
        if not user:
            logger.warning("User authentication failed")
            messages.add_message(
                request, messages.ERROR, "Eve SSO login failed. Please try agin."
            )
        elif not user.is_active:
            messages.add_message(
                request, messages.WARNING, "Your have been banned from this website."
            )
        else:
            login(request, user)
    try:
        login_url = settings.LOGIN_REDIRECT_URL
    except KeyError:
        logger.warning("Settings not properly configured for django-eve-auth.")
        login_url = "/"
    return redirect(login_url)


def logout_user(request):
    """Logout current user."""
    logout(request)
    try:
        logout_url = settings.LOGOUT_REDIRECT_URL
    except KeyError:
        logger.warning("Settings not properly configured for django-eve-auth.")
        logout_url = "/"
    return redirect(logout_url)
