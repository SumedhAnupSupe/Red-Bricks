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
flutter run
```

## Configuration and safety

Never commit credentials, Google service-account files, database URLs, signing keys, production workbook data or photographs. The root `.env.example` contains placeholders only. Production settings reject the development JWT secret and non-PostgreSQL database URLs.

Vercel deployment scaffolding is present, but no Vercel project, production database, secrets, Google integrations or deployment has been configured. See `docs/deployment.md` for the safe preview setup and `AGENTS.md` / `docs/PROJECT_DELIVERABLES.md` for delivery and approval gates.
