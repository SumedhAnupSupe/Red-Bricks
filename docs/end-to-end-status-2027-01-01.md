# Red Bricks local integration verification — 2027-01-01

Latest checkpoint: see “Customer sites update” at the end. Earlier sections are chronological verification history.

End-to-end integration is incomplete. This report records checks from this Codex session, rather than repeating earlier success claims.

## Preserved scope

Branch remains `feat/m1-foundation`. Existing modified and untracked files were preserved. No branch switch, merge, reset, commit, production workbook write, Google write, credential reset or database bootstrap was performed. The synced sources archive was only listed, not modified.

## Verified this session

- Effective database target: PostgreSQL at localhost:5433/redbricks. Migration: `0007_photo_assets`. One administrator already exists; no second administrator was created.
- Backend health: HTTP 200 at 127.0.0.1:8000 and 192.168.2.7:8000, checked from this host. This does not establish phone-to-host connectivity.
- Unauthenticated admin access and invalid login: HTTP 401. Unconfigured internal sync endpoint: HTTP 503.
- Backend pytest: 55 passed, two deprecation warnings. Ruff: passed.
- Flutter analysis: no issues. Flutter tests: 11 passed. Dart formatting: four files checked, zero changed. An initial telemetry-directory permission failure was resolved before these successful checks.
- Existing APK: `dist/red-bricks-test.apk`, 56,805,558 bytes. SHA-256 `0bcda47993df6deb018eeb1cce8efb77b10fa5225e0cafdf734a351ec25f77d7`. Android signature verification passed; signer is Android Debug. Package `com.redbricks.red_bricks`, version 0.2.0 (2), minimum SDK 24, target SDK 36, INTERNET permission present. Not rebuilt this session; no application source changes required a rebuild.
- Android Studio exists at `/opt/android-studio`. ADB listed no connected devices. No APK installation, app launch, camera/gallery, Marathi device UI or native sharing test was performed.
- Existing systemd unit and automatic-start symlink are present; unit specifies Restart=always. Backend was left running and health checks passed. Systemd control/status calls failed with “Failed to connect to bus: No data available”; runtime service state, restart and linger were not verified this session.

## Google and workbook blockers

- `/mnt/data/Red-Bricks-Response-Workbook.xlsx` is absent. No matching file was found in the checked Downloads, repository or project-source locations.
- `sources/attachments.zip` contains the original Responses XLSX, not the separate cleared response workbook. The original was not used as a write destination. The requested response workbook must be attached or supplied at an accessible local path.
- Google Drive/Sheets connector was not connected; a connection option was provided. No spreadsheet was imported or shared.
- Effective backend settings have no Google service-account JSON, spreadsheet ID, Drive photo-folder ID or sync-worker secret. No outbox timer was enabled because the target workbook and identity are not verified.
- Response headers, formulas, Google import fidelity, service-account permissions, Drive uploads and outbox delivery have NOT been verified against a live test workbook.

## Authenticated local test runner

Added `backend/scripts/local_e2e.py`, based on the existing `/tmp/opencode/e2e_verify.py`. Corrections include actual enum values (`4_inch`, `6_inch`, `weekly_salary`), refresh-token rotation/reuse assertions, expected disabled-worker response, random test-account passwords and disabling test accounts/customer at successful completion. API replay is identified separately from real Android offline testing.

The runner prompts for the existing admin username and hidden password. It refuses a database other than local redbricks, a configured Google destination/credential, and mandatory-photo mode. It creates synthetic records and pending outbox jobs; these remain in the local database for inspection. If interrupted or an assertion causes an early exit, test accounts may require cleanup. Review synthetic pending jobs before enabling sync to any workbook intended for operational use.

Only syntax compilation, Ruff and refusal without an interactive password were verified. Authenticated E2E has NOT run because the existing administrator password was not supplied through the local prompt.

Run privately in your own terminal:

```sh
cd ~/development/Red-Bricks/backend
.venv/bin/python scripts/local_e2e.py
```

Do not paste passwords or tokens into chat. This pre-Google runner does not test live Sheets or Drive. Once Google is configured, use dedicated integration tests against the separate test workbook and photo folder.

Postman CLI was attempted with event reporting disabled, but its saved account authentication failed with HTTP 401 before the request. Local HTTP checks were completed with httpx instead; no Postman execution success is claimed.

## Required next inputs

1. Connect Google Drive/Sheets and supply the response XLSX or its accessible local path.
2. Supply only the local path to the authorized service-account JSON and the intended photo-folder URL. Keep the private key out of chat. Confirm folder ownership/access before choosing the upload configuration.
3. Run the local hidden-prompt E2E command and provide its non-secret PASS/FAIL summary.
4. Connect an Android phone with USB debugging authorized, then test app login, forms, camera/gallery, retries, photo preview and sharing.

After those inputs: import a separate workbook, verify exact headers and formulas, grant the backend identity access, configure local secrets and the outbox schedule, run live synthetic submissions/photo upload with duplicate retries, then complete Android QA and rebuild only if needed.

## Follow-up: authenticated E2E permission failure

The user supplied terminal evidence of 11 passing checks through employee login, followed by failure on updating employee permissions. Backend logs confirmed a uniqueness violation on `(user_id, permission)`: replacing the whole collection attempted to reinsert the retained production grant before deleting it.

Updated `backend/app/api/routes/employees.py` to retain unchanged permission rows, remove only revoked grants, and insert only new grants. Added an API regression covering expansion, repeated updates, reduction, duplicate input, clearing and regranting; existing employee sessions immediately observe changes. The regression reproduced the uniqueness failure before the fix. After the fix: **56 backend tests passed**, Ruff passed. The E2E runner now stops on the first failed assertion and reports the permission-update HTTP status.

Restarted `red-bricks-api.service` successfully. Systemd now verified `active`, `running`, `enabled`; health returned HTTP 200. No database migration or APK rebuild was needed. Full authenticated E2E still requires rerunning the hidden-password command. Existing synthetic records from the interrupted run remain; no business records or credentials were changed.

Google Drive is now connected. Read-only inspection found the live source workbook and sales-schema differences (colon in tab name, `Truck no`, and a second photo header). No Google writes have occurred. Selection of the exact response XLSX versus a separate copy of the live workbook remains pending, as do backend Google credentials and Android device authorization.

## Follow-up: response workbook and requested app changes

This section supersedes the earlier pending status where noted.

- User supplied authenticated E2E output: **51 passed, 0 failed** after the permission fix. This was the pre-Google local runner; it does not prove Android or live Google operation.
- Created a separate native copy, **Red Bricks – Response Workbook**, ID `1grFfXl8WnXTN0m-nlXo8ZkyP8kJ2gGyJCpitzR35Gcc`, under the private ChatGPT Drive folder. Original workbook `1VY1a606cJxuyVCqy5eZ0mC_aOVLXMunHc1rciB5lBCw` received no writes.
- Preserved all eight sheets, all **315 formulas** (including 269 summary formulas), tables, headers and supporting sheets. Cleared only the three response sheet bodies. Cell comparison passed after excluding removed historical photo hyperlinks and semantically empty format objects. Empty response rows cause three original summary formulas to show division-by-zero; Sheet7 has a preexisting circular-reference error. Formulas were not changed to hide these conditions. Browser visual review was initially blocked by sign-in; structural comparison is verified.
- Added explicit `live_copy` mapping for the live sales tab name, `Truck no` and extra photo header. Three copied response headers match the adapter exactly. Local `.env` targets only the copy; no Google credentials are configured and no outbox scheduler was enabled.
- English-first UI, original worker/vehicle/kiln dropdown choices, production/sales size branches, payment-type amount labels and bilingual data entry implemented. Original Marathi choice values are retained for spreadsheet compatibility. Numeric entry accepts Devanagari and ASCII digits.
- Password creation/reset/bootstrap minimum is now **4 characters**; existing passwords were not changed. New app sessions last **30 days from login**; refresh rotation preserves that deadline and access tokens are capped at it. Existing sessions keep their original deadline; sign in again for the new duration. Account deactivation and password reset still revoke access.
- Temporary refresh/restore connection errors preserve saved credentials. Session restoration offers retry. Concurrent refresh requests share one refresh operation.
- Added server-side authorized-user OAuth credential support alongside service-account support. Credential files must be private. `scripts/authorize_google.py` uses Google's installed-app OAuth library, a loopback callback and a private ignored token file. Live Google authorization is not yet verified.
- **63 backend tests pass**, Ruff passes. Flutter analysis passes. **16 Flutter tests pass**, including all three forms, bilingual payment submission and Marathi numeric input. Final APK rebuild succeeded.
- Systemd `red-bricks-api.service` restarted, active/running/enabled, health HTTP 200. Effective session duration 30 days. No DB migration needed.
- No Android devices detected by ADB. Real device login, camera, gallery, sharing and network/offline testing remain unverified. The APK is a local LAN test build, still signed with the existing Android Debug certificate; it is not a production release.
- Created Google Cloud project **Red Bricks**, ID `fluent-flame-519501-q1`, after the owner signed into Cloud Console. APIs, OAuth consent/client setup, photo folder, controlled live sync and scheduling remain pending at this checkpoint.

See `docs/google-local-setup.md` for private Google authorization and the remaining integration checks. The old pre-Google E2E runner intentionally refuses now that a spreadsheet destination is configured.

Final local test APK: `dist/red-bricks-test-english.apk`, SHA-256 `66f899ac528de4676f88f5f2bd4b9a7ac2c80d5ae11e11279a75479b62081511`. Signature verified (existing Android Debug certificate), package `com.redbricks.red_bricks`, v0.2.0+2, minSDK24/targetSDK36, INTERNET permission. Uses local LAN HTTP opt-in and backend `http://192.168.2.7:8000`. Prior APK preserved. Google Sheets API enabled in the new Cloud project; owner explicitly approved the Drive API terms before enabling Drive.

Google Cloud follow-up: both Sheets API and Drive API show enabled (Disable API action visible). OAuth consent app name/support contact saved. Exact scope configuration (`spreadsheets`, `drive.file`) was blocked by automatic approval review pending explicit owner approval; no OAuth client or grant has been completed. Cloud Console is left open at scope setup. Prepared local systemd sync service/timer files are not installed or enabled. No live Sheets appends or Drive photo writes have run.

Owner asked to continue while installing the APK. Exact Sheets/drive.file scopes are now saved in Cloud Console. Desktop OAuth client form is prepared as `Red Bricks local backend`; creation awaits the requested action-time approval. Both loopback and LAN health endpoints returned HTTP 200. ADB still reports no authorized device. Database inspection confirms exactly three pending jobs (one per form), three corresponding local records, and one active admin.


## Customer sites update — latest checkpoint

- Implemented multiple named sites per customer, with independent effective-dated 4-inch/6-inch prices per 1,000 bricks. Admin: Customers → Sites and rates → add site → Rates. Names accept English and Marathi.
- New app sales require customer and site selection. Switching customer clears the site. Missing site rates are rejected; customer-level rates never substitute for a selected site. Legacy customer rates remain available to older clients only while that customer has no sites.
- Sales snapshot the site name and rates. Renaming/deactivating a site does not change earlier sales or idempotent replays. Existing sales have no invented site assignment.
- Owner explicitly approved writing “Customer — Site” in the existing Customer column. Adapter regression test verifies this and the unchanged 13-column live-copy sales mapping. No live Google append has occurred.
- Private local PostgreSQL backup created before migration at backend/.secrets/pre-customer-sites.dump (mode 600, ignored). Migration 0008_customer_sites applied successfully to localhost:5433/redbricks. Existing sale count remains 1; no business sites or rates were invented.
- Backend restarted successfully. Loopback and LAN health both HTTP 200; running OpenAPI exposes the site endpoints. Branch remains feat/m1-foundation; no commit/reset/merge/branch switch.
- Backend: 67 tests pass. Flutter: 17 tests pass, including bilingual site selection and clearing it when customer changes. Ruff passes. APK build verification is recorded below when complete.
- Google OAuth client “Red Bricks local backend” has been created in fluent-flame-519501-q1, with approved spreadsheets and drive.file scopes. Both APIs are enabled. Downloaded JSON has not been located; automated download retrieval was rejected by automatic approval review because of its account usage limit. No credential contents were exposed or copied from unrelated projects.
- Google authorization grant, Drive photo folder/upload, controlled Sheets delivery and sync timer activation remain incomplete. The prepared sync timer remains disabled. The earlier user-run 51/51 authenticated local E2E result does not verify these integrations or the new sites feature on a physical phone.
- ADB still lists no connected device. Physical phone installation/login/camera/gallery/share/offline tests remain unverified.

Final sites APK: `dist/red-bricks-test-sites.apk`, version 0.3.0+3, package com.redbricks.red_bricks, minSDK24/targetSDK36, INTERNET permission. Release build succeeded; Android signature verification passed and signing certificate matches the previous English APK. SHA-256: `34162a624e9bca2a416a2e16eb6ff2726c95ed174199129099cbe61690cf7b64`. Install over the earlier test app. Local LAN endpoint remains http://192.168.2.7:8000 with explicit test-only cleartext opt-in. Flutter analysis and formatting pass. Systemd backend is active and enabled. This is still a local test build, not a production release.

## Google authorization and live integration verified

Owner completed Google consent after adding their account as a tester. Private authorized-user JSON saved mode600; fixed authorization writer to include its credential type. OAuth access verified against the separate response copy: eight tabs and all three exact headers. Created private app-owned Red Bricks Photos folder. Synthetic PNG upload, download-byte equality and repeat-upload ID equality passed. Backend .env now points at this OAuth token and folder.

Synced the three existing local E2E records to production A288:K288, sales A448:M448 and payment A347:G347 of their respective response tabs. Native table extents caused append positions below cleared historical rows. All mapped values verified; the payment date is represented by Google's numeric date serial and matches the intended calendar date. All 315 formulas unchanged. Re-running worker found no pending jobs and did not append duplicates. No original production workbook writes. Test records and the synthetic photo are retained for review.

Installed and enabled the five-minute local sync timer after verification; restarted backend with Google settings. External Testing OAuth lifecycle still requires attention for unattended use. Real phone Google authorization, camera/upload/share and complete app-to-Sheet testing remain unverified. Owner additionally requested employee Google sign-in; this is separate from backend Drive/Sheets authorization and is now being implemented.

## Employee Google sign-in implementation

Added native Google sign-in and password-confirmed linking in Flutter. Backend verifies Google ID tokens via google-auth with exact configured audience and signs in only linked active employees. No automatic signup or email-based role grants. Unique Google subject prevents sharing one identity across employee accounts. Same 30-day sessions and existing permissions apply. Backend/database migration 0009 applied after private backup. 70 backend tests and 18 Flutter tests pass; native Google provider is mocked in tests.

Google Cloud Android/Web client registration remains blocked: automatic approval review rejected the client-type selector due to its usage limit. Owner was given exact registration fields. GOOGLE_LOGIN_CLIENT_ID remains unset, so the app explicitly reports unfinished Google setup instead of claiming functional login. Backend health is 200 at loopback and LAN, all three outbox jobs are synced, API and sync timer active. See google-employee-login.md for setup and actual-device checks.

Google prototype APK built and signature verified: `dist/red-bricks-prototype-google.apk`, version 0.4.0+4. Certificate matches the prior APK, so it can update the existing installation. SHA-256 `d1e61cccd38912aa8a4e0286a037be311d012708696d050184d3cddb566e7aa4`. Google login remains gated by missing Web client ID; physical-phone sign-in is not yet verified.

## Employee Google client configuration completed

Owner created Android client Red Bricks Android prototype and Web client Red Bricks employee login in fluent-flame-519501-q1. Verified Android package com.redbricks.red_bricks and SHA-1 1A:52:5C:73:F1:D6:BA:63:71:E1:14:2F:86:B3:8D:3E:1E:C7:A4:90 match the prototype. Configured the Web client ID in private backend/.env and restarted the API. Both loopback and LAN /health return 200; /auth/google/config returns enabled=true with the correct Web audience. Invalid Google ID token is rejected with 401. API and sync timer remain active. No APK rebuild needed because v0.4.0 loads the client ID from the backend. Cloud registrations are no longer blocked. Actual native Google selection/link/login on the user's phone is still unverified; ADB lists no device.

## Requested Neon/Vercel migration and Sheet visibility repair

Confirmed two new user submissions are already synced. All five database records match response-Sheet values. Hid only verified empty template rows on the three response tabs so entries are visible below headers, preserving row addresses and formulas. Production tab visually verified. Added cloud-secret OAuth configuration and deployment exclusions; targeted five tests passed. Neon/Vercel migration is not yet deployed: account connections are required. Local services remain active pending verified cloud cutover. See cloud-migration-status.md.
