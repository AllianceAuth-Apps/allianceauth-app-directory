# flake8: noqa
from .settings_base import *

SECRET_KEY = "this is the test environment"

ROOT_URLCONF = "appdir.urls_test"

# ESI
ESI_SSO_CLIENT_ID = "dummy"
ESI_SSO_CLIENT_SECRET = "dummy"
ESI_SSO_CALLBACK_URL = "http://127.0.0.1:8000/sso/callback"
