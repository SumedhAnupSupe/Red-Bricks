# Employee Google sign-in prototype

This is separate from the backend OAuth grant used to write Sheets and store photos.

## Cloud configuration (completed)

In project fluent-flame-519501-q1 create these clients:

1. Android: Red Bricks Android prototype; package com.redbricks.red_bricks; signing SHA-1 1A:52:5C:73:F1:D6:BA:63:71:E1:14:2F:86:B3:8D:3E:1E:C7:A4:90.
2. Web application: Red Bricks employee login. No redirect URIs or JavaScript origins are needed for native Android ID-token authentication. Only its public client ID is needed by Red Bricks; never put its client secret in the APK.

Set GOOGLE_LOGIN_CLIENT_ID to that Web client ID in private backend/.env, then restart red-bricks-api.service. The APK reads it from /api/v1/auth/google/config; a rebuild is not required. Until configured, Google login reports that setup is incomplete and password login remains available.

## Employee flow

Install the Google prototype APK over the existing test app. Sign in once using the assigned employee username/password. Choose Link Google account, confirm the employee password and select the Google account. After signing out, choose Sign in with Google. An unlinked Google account cannot create an employee or gain permissions. Disabled employees cannot log in. A Google identity can link to only one employee, and replacing an existing link is rejected. Existing passwords remain usable. Sessions use the same 30-day deadline and refresh rotation.

Google ID tokens are validated on the server through google-auth with the configured audience. The client supplies no trusted roles or employee ID. The server uses the verified Google subject, never an email-only automatic account match. No Drive/Sheets scopes are requested for employee login.

## Verification

70 backend tests and 18 Flutter tests pass; Google verification is mocked in automated tests. Database migration 0009_google_login was applied after a private backup. Actual native Google sign-in remains unverified until Cloud registrations and physical phone testing are complete. ADB currently has no connected device. The test APK uses LAN HTTP and the existing debug certificate; production requires HTTPS and production signing/client configuration.

References: https://developers.google.com/identity/sign-in/android/backend-auth and https://pub.dev/documentation/google_sign_in_android/latest/

Current checkpoint: both Cloud clients verified and GOOGLE_LOGIN_CLIENT_ID configured. Live LAN Google config enabled, invalid token rejected with HTTP401. Proceed with the employee linking flow above on the phone; physical-device verification remains pending.
