# Connect local Red Bricks to Google

The separate response workbook is configured locally as `live_copy`. The original production workbook is never a test target. Google authorization and a private photo folder are still needed.

## Personal Google account

Use a Desktop OAuth client for the backend on this computer. Google documents that service accounts cannot own My Drive files; they need a shared drive or authorization on behalf of a human user: https://developers.google.com/workspace/drive/api/guides/about-shareddrives

1. Create/select the owner-approved Red Bricks Cloud project.
2. Enable Google Sheets API and Google Drive API.
3. Configure Google Auth Platform branding and External audience. Add the account that owns the response Sheet as a test user while testing.
4. Create an OAuth client of type **Desktop app**, named `Red Bricks local backend`. Download its JSON to a private local folder. Do not paste its contents into chat or add it to Git.
5. Run locally, substituting only the path to that downloaded file:

   ```sh
   cd ~/development/Red-Bricks/backend
   .venv/bin/python scripts/authorize_google.py --client /absolute/path/to/client_secret.json
   ```

   The browser handles account selection and consent. The script uses Google's OAuth library and a loopback callback, and writes the token to `backend/.secrets/authorized-user.json` with mode 600 in a mode-700 directory. It never prints passwords, authorization codes or tokens. The optional dependency is `pip install '.[google-setup]'` (already installed locally).

6. After authorization, verify the configured response Sheet headers with these credentials, create a private `Red Bricks Photos` folder through this same OAuth client, and set local `GOOGLE_OAUTH_TOKEN_FILE` and `GOOGLE_DRIVE_FOLDER_ID`. A folder created solely through another connector may not be accessible under `drive.file`; use this app to create its own folder. Do not enable the outbox scheduler until synthetic pending jobs have been reviewed and a controlled live test succeeds.

The requested scopes are Sheets read/write and `drive.file` (only Drive files this OAuth app creates or is granted access to). The Sheets scope is not limited to a single workbook; the backend destination must remain the configured response copy.

Google's External **Testing** grants for these scopes expire after seven days. This is separate from the app's 30-day employee login. Review publishing/verification requirements before relying on unattended operation: https://developers.google.com/identity/protocols/oauth2

Do not publish the OAuth app, accept new legal terms, enable billing, or grant consent on the owner's behalf without the required approval. No paid resources are needed for the local app setup described here.

## Remaining acceptance checks

- Verify OAuth refresh and access to the response workbook.
- Create private photo folder and verify upload/download using a synthetic image.
- Submit each form, sync exactly once, and verify the mapped values in the response Sheet.
- Verify retries do not duplicate rows/photos; retain audit records.
- Only then configure the scheduled outbox runner and mandatory employee photos.
- Connect an authorized Android phone and test login, forms, camera/gallery, offline behavior and sharing.

## Prepared local scheduler

`deployment/systemd/red-bricks-sync.service` and `.timer` are prepared but **not installed or enabled**. After successful live integration and pending-job review, install them into the user's systemd directory and enable the timer. It processes one durable pending job every five minutes. It requires the local OAuth file and does not place secrets in the unit file. Ambiguous writes remain in manual review; they must never be blindly retried.

## Current setup checkpoint

Cloud project fluent-flame-519501-q1 and Desktop client “Red Bricks local backend” are created. Sheets and Drive APIs are enabled and the owner-approved scopes are saved. The client JSON download has not been located. Automated download retrieval was rejected by approval review because its account usage limit was reached. Obtain the downloaded file's local path privately; do not copy credentials from another Cloud project. Account consent and all live acceptance checks above remain pending.
