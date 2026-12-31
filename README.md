# Red Bricks

Marathi-first internal Android application for brick production, sales and worker payments.

## Technology

- Flutter / Dart Android client
- FastAPI backend
- Managed PostgreSQL for application data
- Existing Google Sheets workbook for operational response records
- Google Drive for photographs

## Repository layout

- `mobile/` — Flutter application source
- `backend/` — FastAPI service, database models, Alembic migrations and tests
- `api/` — Vercel Python Function entry point
- `docs/` — product, architecture, compatibility and deployment documentation

## Backend local development

From `backend/`:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
cp ../.env.example .env
# Edit .env with a local PostgreSQL URL and a random JWT secret.
alembic upgrade head
ruff check .
pytest -q
uvicorn app.main:app --reload
```

The health endpoint is `GET /health`. Versioned API routes are under `/api/v1`.

To bootstrap the first administrator against the configured database, set `ADMIN_USERNAME`, `ADMIN_DISPLAY_NAME` and `ADMIN_PASSWORD` (at least 16 characters) in the server environment and run `python -m app.bootstrap_admin`. The command refuses to run if an administrator already exists. Do not commit those values.

## Mobile

The Flutter source package is under `mobile/`. Generate Android platform runner files with the Flutter SDK before running on Android:

```bash
cd mobile
flutter create --platforms=android .
flutter pub get
flutter test
flutter run --dart-define=API_BASE_URL=http://10.0.2.2:8000
```

## Configuration and safety

Never commit credentials, Google service-account files, database URLs, signing keys, production workbook data or photographs. The root `.env.example` contains placeholders only. Production settings reject the development JWT secret and non-PostgreSQL database URLs.

The Google Drive photo adapter and Google Sheets outbox worker are implemented and tested with fake providers. They are not connected to a live Drive folder or spreadsheet. Before enabling them, configure the service-account JSON, a dedicated Drive folder, an owner-approved test spreadsheet ID, and the sync worker secret as documented in 'docs/deployment.md'. The scheduled workflow 'sync-outbox.yml' runs after it is enabled on the default branch and its GitHub secrets are configured.

Vercel deployment scaffolding is present, but no Vercel project, production database, secrets or deployment has been configured. See 'docs/user-guide-mr.md' for the Marathi employee/admin guide, 'docs/deployment.md' for preview deployment and the protected signed-APK workflow, and 'AGENTS.md' / 'docs/PROJECT_DELIVERABLES.md' for delivery and approval gates.
