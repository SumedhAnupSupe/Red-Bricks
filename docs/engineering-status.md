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
| M1 — Engineering foundation | In progress | FastAPI, initial Flutter source, backend tests, lint/test CI and environment templates committed. CI is queued; Flutter SDK/device validation and Android runner generation remain. |
| M2 — Database, authentication and permissions | In progress | SQLAlchemy identity models, initial Alembic migration, Argon2 password hashing, short-lived JWT access tokens with a per-user token version, hashed rotating refresh tokens, login/me/logout/refresh endpoints, admin employee creation/list/update/password reset, per-form permission model and guarded first-admin bootstrap added. Tests now cover all eight permission combinations, login/current-user, refresh replay rejection, employee-vs-admin access, deactivation and password-reset session revocation. CI has not completed. Production DB migration verification and security review remain. |
| M3 — Customer master and rates | Not started | Customer source, rate effective-date semantics and financial rounding policy need owner decisions. |
| M4 — Employee forms | Not started | Verified form mapping exists; numeric validation and some business semantics need confirmation. |
| M5 — Google integrations | Not started | Requires approved test workbook, Google API access and Drive ownership model. |
| M6 — Admin experience | Not started | Depends on records, customers and integration status. |
| M7 — Quality and release | Not started | Requires agreed Android device matrix, deployment access and signing-key process. |

## Work completed in this branch

- Added a workbook audit addendum and exact response-tab header/formula compatibility notes.
- Added a FastAPI health endpoint and versioned API routing under `/api/v1`.
- Added SQLAlchemy identity models for users, form permissions and refresh tokens.
- Added Alembic configuration and the initial identity migration.
- Added Argon2 password hashing, JWT access-token creation/verification, random refresh tokens stored only as SHA-256 digests, refresh rotation and logout revocation.
- Added login, refresh, logout and current-user endpoints.
- Added administrator-only employee list/create/update endpoints and a guarded one-time administrator bootstrap command.
- Added tests for password/token primitives, multi-form permission assignment, login/current-user, refresh replay rejection, employee-vs-admin access and account deactivation.
- Added backend dependency and local migration/bootstrap instructions.
- Added initial Flutter app source and widget test.
- Added GitHub Actions backend lint/test workflow.

## Verification

- Earlier isolated health endpoint test: **1 passed** (before M2 dependencies/routes were added).
- M2 tests: committed, **not yet verified locally or by completed CI**; latest GitHub Actions run remains queued.
- GitHub Actions runs: queued at last inspection; no completed conclusion available.
- Ruff: not available locally; CI installs it.
- Flutter/Dart: not installed in the execution environment; Flutter source/test not executed.
- PostgreSQL migration: not run against a real PostgreSQL instance.
- Google Sheets/Drive and Vercel: no live access configured; no live integration or deployment attempted.

## Owner inputs needed

1. Live Google Sheet URL and access to an owner-created test copy (no production writes).
2. Approved Google Drive folder and service identity/sharing model.
3. Initial customer master and customer-specific 4-inch/6-inch rates.
4. Financial rounding and rate-effective-date rules.
5. Whether sales employees see rate/amount previews.
6. Admin correction behaviour and supported Android version/device matrix.

Never send passwords, private keys, service-account JSON, database URLs or signing keys in chat. Use secure secret-manager access when the relevant milestone is reached.

## Next engineering task

Finish and verify M2: run CI, cover all eight employee form-permission combinations and password reset, inspect migration behaviour on PostgreSQL, and review token rotation/deactivation edge cases. Then proceed to M3 customer and rate models while requesting only the owner decisions that block financial correctness.
