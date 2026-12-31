# Red Bricks — Backend deployment

## Current deployment state

The repository contains a Vercel Python Function entry point and dependency manifests.
This is deployment scaffolding only: no Vercel project has been linked, no environment
variables have been configured, no database has been provisioned, and no production
deployment has been performed.

## Vercel project settings

- Framework preset: Other
- Root directory: repository root
- Build command: leave unset (Python Functions are detected from `api/`)
- Output directory: leave unset
- Install command: use the repository root `requirements.txt`
- Runtime: Vercel-supported Python runtime selected by the platform

The root `api/index.py` imports the FastAPI application from `backend/app/main.py`.
The root rewrite forwards application paths to that function. Verify `/health`,
`/docs` and `/api/v1/auth/login` on a preview deployment before production use.

## Required environment variables

Configure these in Vercel Project Settings → Environment Variables. Never commit real values.

| Variable | Required | Notes |
|---|---:|---|
| `APP_ENV` | Yes | Set to `production`; enables production secret/database validation. |
| `DATABASE_URL` | Yes | PostgreSQL URL. Use the provider's serverless-compatible pooled endpoint where available. |
| `JWT_SECRET` | Yes | Unique random secret, at least 32 characters. Do not reuse the development default. |
| `JWT_ISSUER` | Recommended | Keep `red-bricks-api` unless issuer migration is planned. |
| `ACCESS_TOKEN_MINUTES` | Optional | Defaults to 20. |
| `REFRESH_TOKEN_DAYS` | Optional | Defaults to 14. |
| `GOOGLE_SERVICE_ACCOUNT_JSON` | Required for photo uploads | Service-account JSON stored as a Vercel secret; never commit it. |
| `GOOGLE_DRIVE_FOLDER_ID` | Required for photo uploads | Dedicated Drive folder shared with the service-account email. |
| `MAX_PHOTO_BYTES` | Optional | Defaults to 3,000,000 bytes; database constraint caps photos at 3 MB. |
| `REQUIRE_EMPLOYEE_PHOTOS` | Optional | Set to `true` only after the Drive folder and upload flow are verified. |
| `GOOGLE_SPREADSHEET_ID` | Required for Sheets sync | ID of an owner-approved test workbook first; never use the uploaded source XLSX as a write target. |
| `SYNC_WORKER_SECRET` | Required for scheduled sync | High-entropy secret shared only with the GitHub Actions repository secret of the same name. |

Use a managed PostgreSQL service with TLS and a connection pool sized for serverless
concurrency. The current SQLAlchemy engine is deliberately configured with a small
per-instance pool; verify aggregate connection limits against the selected database.

## Database migration procedure

Migrations are a release operation, not an application-startup side effect.

1. Back up the target database.
2. Set the exact production `DATABASE_URL` in a secure local/CI environment.
3. From `backend/`, run `alembic upgrade head`.
4. Verify `alembic current` and run a read-only health check.
5. Deploy the matching application commit.
6. Keep the prior application commit and database backup available for rollback planning.

Do not run migrations against a database containing business data until the owner has
approved the environment and backup procedure.

## Bootstrap the first administrator

Run `python -m app.bootstrap_admin` from `backend/` in a controlled environment with
the production database URL and these temporary environment variables:

- `ADMIN_USERNAME`
- `ADMIN_DISPLAY_NAME`
- `ADMIN_PASSWORD` (at least 16 characters)

The bootstrap command refuses to create another administrator if one already exists.
Use a secure terminal/secret manager; never paste credentials into chat or commit them.

## Google Drive photo storage

The backend now has a Google Drive adapter and a photo upload endpoint. Production and
sales photos are validated as JPEG, PNG or WebP, limited to 3 MB, and uploaded with
generated filenames. The mobile app compresses photos to JPEG before upload. Share only
the dedicated destination folder with the service-account email; do not enable public
link sharing. The photo upload API is idempotent and the resulting photo asset ID is
attached to the employee submission.

The Drive adapter persists the upload idempotency key in Drive appProperties, searches for an already accepted upload before creating a new file, and does not blindly retry non-idempotent create requests. Adapter tests cover recovery of an existing remote file and the no-blind-retry policy. No live Drive folder or service account has been configured or used in this repository. Configure credentials only in a
secure environment, verify upload and folder permissions with a non-production folder,
then set `REQUIRE_EMPLOYEE_PHOTOS=true` for production so the API rejects submissions
without an attached photo.

## Google Sheets outbox worker

The repository now contains a Google Sheets adapter and a secret-protected endpoint that
processes one pending outbox job per request. The scheduled workflow
'.github/workflows/sync-outbox.yml' invokes it every five minutes after it is enabled
on the default branch.

Configure these GitHub repository secrets:

- 'RED_BRICKS_API_URL': deployed HTTPS API base URL, without a trailing slash.
- 'SYNC_WORKER_SECRET': same high-entropy value configured in Vercel.

The service account must have edit access to the approved spreadsheet. The adapter writes
only to the three existing response tabs and preserves their observed column order.
It does not modify the summary sheet or unrelated tabs.

**Correction safety:** if a submission already has a recorded spreadsheet row, the worker
does not append or overwrite it. It marks the job 'manual_review' because the owner has
not approved a row-update versus correction-row strategy. Ambiguous network outcomes and
stale processing jobs are also marked 'manual_review' to avoid duplicate appends.
Only definitive Google API rejections can be retried automatically from the admin UI.

Vercel functions are request-scoped; the worker processes one job per HTTP request and
does not rely on in-process background tasks. The scheduled workflow is a trigger, not
proof of successful synchronization. The outbox must show 'synced' and a spreadsheet
range before a submission is considered synchronized.

No live spreadsheet ID or service-account credentials have been configured. Start with
an owner-approved test workbook copy, never the uploaded source XLSX or production
workbook.

## Preview verification checklist

- [ ] Preview uses a dedicated non-production PostgreSQL database.
- [ ] `APP_ENV=production` validation succeeds with a unique secret and PostgreSQL URL.
- [ ] `GET /health` returns the service health response.
- [ ] `GET /docs` renders the OpenAPI schema.
- [ ] Database migrations succeed from a clean database.
- [ ] First-admin bootstrap works once and refuses a second bootstrap.
- [ ] Login, refresh, logout and permission guards work over HTTPS.
- [ ] Serverless cold start and database connection usage are within provider limits.
- [ ] No Google production workbook or Drive folder is connected.


## Signed release APK workflow

A protected manual workflow is defined at **Actions → Android Signed Release APK → Run workflow**. GitHub requires a `workflow_dispatch` workflow to exist on the default branch; merge this feature branch through the normal review process before attempting to dispatch it.
It first runs Dart formatting, Flutter analysis and widget tests, then generates the Android
project and signs the release APK using GitHub Actions secrets. Configure these secrets:

- `ANDROID_KEYSTORE_BASE64`: base64-encoded upload keystore.
- `ANDROID_KEYSTORE_PASSWORD`: keystore password.
- `ANDROID_KEY_ALIAS`: upload-key alias.
- `ANDROID_KEY_PASSWORD`: upload-key password.

Supply the deployed HTTPS API base URL as the `api_base_url` workflow input. The workflow
fails closed if the URL is not HTTPS, a signing secret is missing, or the generated Gradle
template does not match the expected signing configuration. It uploads the signed APK and
a SHA-256 checksum as a 30-day Actions artifact. The signing keystore is not committed.

Do not use a debug keystore for distribution. Keep a separately backed-up copy of the
upload keystore and its credentials under owner-controlled secure storage.
