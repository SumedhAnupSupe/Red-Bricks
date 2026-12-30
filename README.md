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
- `backend/` — FastAPI service and tests
- `docs/` — product, architecture and compatibility documentation

## Backend local checks

From `backend/`:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
ruff check .
pytest -q
uvicorn app.main:app --reload
```

The health endpoint is available at `GET /health`.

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

Copy `.env.example` to a local `.env` only for local development. Never commit credentials, Google service-account files, database URLs, signing keys, production workbook data or photographs.

No production integration or deployment is configured yet. See `AGENTS.md` and `docs/PROJECT_DELIVERABLES.md` for delivery and approval gates.
