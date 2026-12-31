# Red Bricks — Engineering Status

**Last updated:** 2026-12-31  
**Working branch:** `feat/m1-foundation`  
**Base:** `docs/m0-discovery-audit`  
**Production deployment:** None  
**Production Google writes:** Not authorized or attempted

## Milestone status

| Milestone | Status | Evidence / remaining gate |
|---|---|---|
| M0 — Discovery and compatibility | In progress | Owner-confirmed current XLSX and supplied form exports audited. Live workbook permissions, test-copy verification, Apps Script triggers and owner decisions remain. |
| M1 — Engineering foundation | In progress | FastAPI and Flutter employee app foundation committed; separate backend and Flutter CI workflows added. Flutter CI result, Android runner generation and device validation remain. |
| M2 — Database, authentication and permissions | In progress | Identity models, migration, Argon2, JWT token-version invalidation, hashed refresh tokens, login/me/logout/refresh, employee administration, all eight permission combinations and password-reset tests are committed. Source issues discovered during recheck were corrected; atomic refresh rotation added. CI remains queued and PostgreSQL migration is not yet verified. |
| M3 — Customer master and rates | In progress | Customer CRUD/status, sales-authorized active-customer listing, effective-dated 4-inch/6-inch rate history, durable sale records, per-size rate snapshots, idempotent submission handling, migration and API tests are committed. Financial totals/rounding and photo/Sheets sync remain. |
| M4 — Employee forms | In progress | Backend production, sales and worker-payment persistence and regression tests are committed. Flutter now has Marathi login, permission-filtered employee dashboard and initial production, sales and worker-payment submission screens connected to the API. Photo capture/upload, field confirmation, device QA and Sheets sync remain. |
| M5 — Google integrations | In progress (foundation only) | Durable PostgreSQL outbox jobs are created atomically with sales, production and worker-payment records; admin status listing and failed-job requeue endpoints exist. Google API execution, test workbook and Drive credentials/access remain blocked. |
| M6 — Admin experience | Not started | Depends on records, customers and integration status. |
| M7 — Quality and release | Not started | Requires agreed Android device matrix, deployment access and signing-key process. |

## Work completed in this branch

- Added workbook audit and exact response-tab header/formula compatibility notes.
- Added FastAPI health endpoint and versioned API routing under `/api/v1`.
- Added SQLAlchemy identity models, initial Alembic migration, Argon2 password hashing, JWT access tokens with token-version invalidation and hashed rotating refresh tokens.
- Added login, refresh, logout and current-user endpoints.
- Added administrator-only employee list/create/update/password-reset endpoints and guarded first-admin bootstrap.
- Added tests for password/token primitives, all eight permission combinations, login/current-user, refresh replay rejection, employee-vs-admin access, deactivation and password reset.
- Repaired malformed literal escape sequences found in the identity model, settings and employee administration source.
- Made refresh-token rotation an atomic compare-and-set operation to reject concurrent replay.
- Added customer master with create/list/update, active/inactive status and sales-permission-only active-customer listing.
- Added separate per-customer/per-brick-size rate history with effective dates, uniqueness protection and no update/delete API.
- Added customer/rate migration and API tests.
- Added sales persistence for both brick sizes, date-based rate selection and immutable per-size rate snapshots.
- Added server-side validation for quantities/kilns, active customer and required effective rates.
- Added UUID idempotency keys; exact retries return the original record, while key reuse with changed payload is rejected.
- Added admin sales listing and sales-permission enforcement.
- Added production records with challan/date/worker/size/quantity/cage count/kiln, plus worker-payment records with advance/weekly type, decimal amount and optional payment note.
- Added independently permission-guarded production and worker-payment APIs, admin review lists and idempotent retry handling.
- Added employee-record migration and tests for role isolation, validation and duplicate retry behaviour.
- Added a durable spreadsheet outbox with unique submission identity, status/attempt/error/row metadata and a migration.
- Enqueue sales, production and worker-payment sync jobs in the same database transaction as each submission.
- Added paginated admin sync-job listing and a controlled retry-to-pending endpoint for failed jobs; no Google worker is connected yet.
- Added GitHub Actions concurrency cancellation to prevent superseded branch runs from accumulating.\n- Configured Ruff to ignore FastAPI's intentional dependency-default pattern, then run auto-fix and a strict lint check.\n- Added sales regression tests for a 6-inch-only conditional branch, and sync-job admin authorization plus rejection of retrying pending jobs.\n- Added Flutter API client with secure token storage, access-token refresh and Marathi error handling.\n- Implemented Marathi login, role/permission-aware employee dashboard, production form, conditional sales form and worker-payment form.\n- Added Flutter widget coverage for login and a dedicated Flutter CI workflow (format, analyze and widget tests).

## Verification

- Earlier isolated health endpoint test: **1 passed** (before M2 dependencies/routes were added).
- M2 and M3 tests: committed, **not yet verified locally or by completed CI**.
- GitHub Actions: jobs were queued without an assigned runner at last inspection; no completed conclusion is available. Concurrency cancellation has now been added, but runner availability remains external.
- Ruff: not available in the execution environment.
- Flutter/Dart: not installed in the execution environment; Flutter source/test not executed locally. A dedicated Flutter CI workflow has been added and is awaiting its first completed run.
- PostgreSQL migrations: not run against a real PostgreSQL instance.
- Google Sheets/Drive and Vercel: no live access configured; no live integration or deployment attempted.

## Owner inputs needed

1. Live Google Sheet URL and access to an owner-created test copy (no production writes).
2. Approved Google Drive folder and service identity/sharing model.
3. Initial customer master and customer-specific 4-inch/6-inch rates.
4. Financial rounding and rate-effective-date rules (the initial API stores rate effective dates by brick size; confirm this model before financial totals are enabled).
5. Whether sales employees see rate/amount previews.
6. Admin correction behaviour and supported Android version/device matrix.

Never send passwords, private keys, service-account JSON, database URLs or signing keys in chat. Use secure secret-manager access when the relevant milestone is reached.

## Next engineering task

Verify Flutter CI and inspect any analyzer/test failures; generate Android platform scaffolding and run a debug build once Flutter CI is green. Next implement photo metadata and secure upload orchestration, then the Google Sheets worker/adapter against an owner-approved test workbook. Confirm numeric units and payment semantics with the owner before treating the employee forms as release-ready. Continue using a test workbook for all Google integration work.
