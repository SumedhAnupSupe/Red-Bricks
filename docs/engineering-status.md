# Red Bricks — Engineering Status

**Last updated:** 2026-12-31  
**Working branch:** `feat/m1-foundation`  
**Base:** `docs/m0-discovery-audit`  
**Production deployment:** None  
**Production Google writes:** Not authorized or attempted

## Milestone status

| Milestone | Status | Evidence / remaining gate |
|---|---|---|
| M0 — Discovery and compatibility | In progress | Supplied Forms and current XLSX export inspected. Workbook inventory, response headers and formula dependencies recorded. Live Google access, test-copy verification and owner decisions remain. |
| M1 — Engineering foundation | In progress | FastAPI health endpoint, backend test, pyproject, CI workflow, env template, gitignore and initial Flutter source/test package added. Flutter platform runner generation and SDK validation remain. |
| M2 — Identity and permissions | Not started | Requires database foundation and auth design. |
| M3 — Customer master and rates | Not started | Customer source, rate semantics and rounding policy need owner decisions. |
| M4 — Employee forms | Not started | Verified PDF field mapping exists; unresolved numeric and conditional details remain. |
| M5 — Google integrations | Not started | Requires approved test workbook, Google API access and Drive ownership model. |
| M6 — Admin experience | Not started | Depends on identity, records and integrations. |
| M7 — Quality and release | Not started | Requires agreed Android device/minimum version, deployment access and signing-key process. |

## Work completed in this branch

- Added a workbook audit addendum recording the owner-confirmed current export and eight-tab inventory.
- Recorded exact response-tab header sequences and observed formula dependencies.
- Added a minimal FastAPI application with `GET /health`.
- Added a backend test for the health endpoint.
- Added backend project metadata and development dependencies.
- Added a backend GitHub Actions workflow for lint and test.
- Added a placeholder-only environment template and secret/build artifact ignore rules.
- Added the initial Flutter app source, pubspec and a widget test.
- Added local development instructions to README.

## Verification performed

- Local isolated FastAPI health test: **1 passed**.
- Repository CI workflow: added but not yet observed running on GitHub.
- Ruff: not available in the execution environment; CI installs it.
- Flutter/Dart: not installed in the execution environment; Flutter source and test have not been executed.
- Android platform runner: not yet generated; run `flutter create --platforms=android .` from `mobile/` with the Flutter SDK before device/build checks.
- Google Sheets, Drive, PostgreSQL and Vercel: no live credentials or deployment access configured; no live integration attempted.

## Owner inputs needed later

1. Live Google Sheet URL and access to an owner-created test copy (no production writes).
2. Approved Google Drive folder and service identity/sharing model.
3. Initial customer master and customer-specific rate source.
4. Financial rounding and rate-effective-date rules.
5. Whether employees see rate/amount previews.
6. Admin correction behaviour and supported Android version/device matrix.

Do not send passwords, private keys, service-account JSON, database URLs or signing keys in chat. Use secure secret-manager access when the relevant milestone is reached.

## Next engineering task

Complete the M1 executable Flutter/Android bootstrap and backend environment/database foundation, then add CI evidence. In parallel, finish M0 live-workbook compatibility verification once the owner supplies a test-copy URL and scoped Google access.
