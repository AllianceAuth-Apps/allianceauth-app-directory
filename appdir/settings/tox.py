from .base import *  # noqa: F403

SECRET_KEY = "this is the test environment for tox"  # noqa: S105


ROOT_URLCONF = "appdir.urls.tox"

# ESI
ESI_SSO_CLIENT_ID = "dummy"
ESI_SSO_CLIENT_SECRET = "dummy"  # noqa: S105
ESI_SSO_CALLBACK_URL = "http://127.0.0.1:8000/sso/callback"
