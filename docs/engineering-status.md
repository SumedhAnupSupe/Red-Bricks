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
| M1 — Engineering foundation | In progress | FastAPI and Flutter foundation committed. Flutter CI run 52918522783 passed and uploaded a debug APK artifact (77.3 MB, expires 2027-01-14). Device validation remains. |
| M2 — Database, authentication and permissions | In progress | Identity models, migration, Argon2, JWT token-version invalidation, hashed refresh tokens, login/me/logout/refresh, employee administration, all eight permission combinations and password-reset tests are committed. Source issues discovered during recheck were corrected; atomic refresh rotation added. Backend CI run 52919183708 passed lint, PostgreSQL migrations and the full API suite (33 tests). Real production database provisioning and operational backup/restore verification remain. |
| M3 — Customer master and rates | Implementation complete; owner data pending | Customer CRUD/status, sales-authorized active-customer listing, effective-dated 4-inch/6-inch rate history, durable sale records and per-size rate snapshots are implemented and tested. Initial customer/rate data and financial display/rounding decisions remain owner inputs. |
| M4 — Employee forms | Feature implementation complete; device QA pending | Backend production, sales and worker-payment persistence and Flutter Marathi forms are implemented. Production/sales photo capture, compression, authenticated Drive upload, photo preview/share, and persistent offline JSON submission queue are implemented. Local editable drafts, field confirmation and real-device QA remain. |
| M5 — Google integrations | Adapter/worker implemented; live validation blocked | Google Drive upload/download adapter, photo metadata, Google Sheets row mapping, header guard, durable outbox worker, secret-protected worker endpoint, scheduled workflow and admin reconciliation are implemented. No live service account, Drive folder or owner-approved test workbook has been configured; production integration remains unverified. |
| M6 — Admin experience | Feature implementation complete; device QA pending | Marathi admin hub includes employee/customer/rate management, submission review, reason-required approve/reject, controlled corrections with full before/after audit snapshots, review reset after correction, sync retry and manual Sheets reconciliation with explicit confirmation/audit. Device QA remains. |
| M7 — Quality and release | In progress | CI covers backend PostgreSQL migrations/tests and Flutter formatting/analysis/widget tests/debug APK builds. Remaining gates: live test integrations, Android device QA, preview deployment, backup/restore rehearsal, signing-key process and signed release APK. |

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
- Added Google Sheets response-tab mapping and header validation, RAW-value appends to prevent formula injection, numeric payment values for existing summary formulas, and a one-job-per-request worker that routes ambiguous outcomes to manual review.
- Added a secret-protected internal sync endpoint, five-minute GitHub Actions schedule, and admin reconciliation actions that require a reason and explicit confirmation before retrying an uncertain append.
- Added Google Drive photo storage, MIME/signature/size checks, owner/admin-only photo retrieval, mobile camera/gallery capture, JPEG compression, preview and native sharing.
- Enqueue sales, production and worker-payment sync jobs in the same database transaction as each submission.
- Added paginated admin sync-job listing and a controlled retry-to-pending endpoint for failed jobs; no Google worker is connected yet.
- Added GitHub Actions concurrency cancellation to prevent superseded branch runs from accumulating.\n- Configured Ruff to ignore FastAPI's intentional dependency-default pattern, then run auto-fix and a strict lint check.\n- Added sales regression tests for a 6-inch-only conditional branch, and sync-job admin authorization plus rejection of retrying pending jobs.\n- Added Flutter API client with secure token storage, access-token refresh and Marathi error handling.\n- Implemented Marathi login, role/permission-aware employee dashboard, production form, conditional sales form and worker-payment form.\n- Added Flutter widget coverage for login and a dedicated Flutter CI workflow (format, analyze, widget tests and ephemeral Android debug APK build/artifact upload).\n- Added an encrypted local submission queue in Flutter secure storage; transport-failed submissions retain their original idempotency key and are retried in order after authentication is restored.
- Added mobile administrator screens for employee account management, permission selection during creation, permission editing, customer management, effective-dated customer rates, read-only production/sales/worker-payment review and outbox review/retry.
- Hardened malformed offline-queue handling to fail closed rather than overwrite unreadable queued data; updated the Marathi retry message to describe the actual next-session retry trigger.
- Added admin review decisions for production, sales and worker-payment submissions. Each approve/reject decision requires a reason, updates review metadata, and writes an audit row with before/after review state and actor. Added admin-only audit-history API and Marathi mobile review controls/history dialog.
- Added admin correction APIs for all three submission types with allowlisted fields, full schema revalidation, reason-required before/after audit snapshots, review reset to pending and outbox re-queue.
- Added a mobile manual-sync reconciliation flow and request test.
- Added an employee dashboard offline-queue status card with a per-account pending count, a manual sync action, and a refresh when returning from a form; added widget coverage for the count and cross-account isolation.
- Added a protected, manually dispatched signed-release APK workflow. It requires an HTTPS API URL and four Android signing secrets; it never falls back to a debug key.
- Hardened Google Drive photo idempotency: the adapter tags files with an employee/form-scoped stable app property, searches for a prior accepted upload before creating, and disables blind automatic retries for non-idempotent create calls; fake-provider tests cover recovery and retry policy.

## Verification

- Backend CI run 52926453056: **success** — Ruff lint passed, all Alembic migrations upgraded a clean PostgreSQL 16 service database, and pytest reported **53 passed**, including Drive idempotency recovery and no-blind-retry tests.
- Flutter CI run 52923989598: **success** — formatting, analysis, widget tests, Android scaffold generation, debug APK build and artifact upload passed. Artifact `red-bricks-debug-apk` (81,562,601 bytes) was uploaded and expires 2027-01-14. The subsequent dashboard queue-status change has a new CI run in progress.
- Earlier isolated health endpoint test: **1 passed** (before M2 dependencies/routes were added).
- M2 and M3 tests: committed; backend CI run 52913863722 passed lint and the full pytest suite.
- Backend CI run 52913863722 passed (lint and full pytest suite). Flutter CI run 52915321823 passed formatting, analysis, widget tests, Android scaffold generation and debug APK build; artifact `red-bricks-debug-apk` (77,278,458 bytes) was uploaded. Run 52916829491 passed the offline-queue hardening commit `0c2d594`. Flutter CI run 52917535260 passed the employee permission and read-only submission-review changes and uploaded artifact `red-bricks-debug-apk` (77,298,672 bytes; expires 2027-01-14). The subsequent audited-review workflow changes are awaiting CI.
- Ruff: not available in the execution environment.
- Flutter/Dart: not installed in the execution environment; source/tests are verified through GitHub Actions. CI run 52915321823 passed and uploaded the debug APK artifact. Later changes are not yet covered by a completed CI run.
- PostgreSQL migrations: not run against a real PostgreSQL instance.
- Google Sheets/Drive and Vercel: no live access configured; no live integration or deployment attempted.

## Release workflow

`.github/workflows/android-release.yml` defines a manual signed-APK build. GitHub only dispatches `workflow_dispatch` workflows present on the default branch, so this workflow becomes runnable after the feature branch is approved and merged. It requires `ANDROID_KEYSTORE_BASE64`, `ANDROID_KEYSTORE_PASSWORD`, `ANDROID_KEY_ALIAS` and `ANDROID_KEY_PASSWORD` as GitHub Actions secrets, plus an HTTPS `API_BASE_URL` workflow input. No signing key is stored in the repository and no signed APK has been generated.

## Owner inputs needed

1. Live Google Sheet URL and access to an owner-created test copy (no production writes).
2. Approved Google Drive folder and service identity/sharing model.
3. Initial customer master and customer-specific 4-inch/6-inch rates.
4. Financial rounding and rate-effective-date rules (the initial API stores rate effective dates by brick size; confirm this model before financial totals are enabled).
5. Whether sales employees see rate/amount previews.
6. Admin correction behaviour and supported Android version/device matrix.

Never send passwords, private keys, service-account JSON, database URLs or signing keys in chat. Use secure secret-manager access when the relevant milestone is reached.

## Next engineering task

Finish CI for manual sync reconciliation and the Sheets RAW/numeric mapping hardening; fix any regressions before adding features. Then complete owner-approved test-workbook/Drive validation, Vercel preview deployment with a non-production PostgreSQL database, backup/restore rehearsal, and real Android device QA. Do not connect the production workbook or create a signed release APK until the owner provides approved integration access, device matrix and signing-key workflow.
