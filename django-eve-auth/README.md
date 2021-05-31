# Eve Auth

## Overview

Eve Auth enabled users to authenticate and login to a Django website using their Eve Online account

- Users can authenticate through Eve Online SSO
- New users are automatically created as needed and linked to the Eve Online SSO account
- When characters change ownership they can no longer login to the previous account for security reasons

## Settings

- ESI_SSO_CLIENT_ID: Client ID of Eve app
- ESI_SSO_CLIENT_SECRET: Client Secret of Eve app
- ESI_SSO_CALLBACK_URL: Callback URL from Eve App
