# Red Bricks — Architecture Discovery (M0)

**Status:** Discovery baseline plus initial M1/M2 implementation. Authentication and database foundation are in progress; not production-ready.  
**Source of truth:** `AGENTS.md` and `docs/PROJECT_DELIVERABLES.md`.  
**Audit date:** 2026-12-31.

## Verified product decisions

- Android client: Flutter / Dart; Marathi-first UI.
- API: Python / FastAPI, planned for Vercel.
- Application data: managed PostgreSQL.
- Operational record destination: existing Google Sheets workbook.
- Photograph storage: Google Drive.
- Roles: administrator and employees with independently combinable production, sales and worker-payment permissions.
- Customer rates: separate 4-inch and 6-inch values per 1,000 bricks, with effective-dated history and immutable sale snapshots.
- Distribution: signed Android APK.

## Repository state

Repository: `SumedhAnupSupe/Red-Bricks`  
Default branch: `main`  
The feature branch `feat/m1-foundation` now contains an initial Flutter source package, FastAPI health endpoint, SQLAlchemy identity models, Alembic identity migration, authentication/employee administration routes, backend tests and CI workflow. These changes are not merged to `main`; see `engineering-status.md` for actual verification state.

## Target logical architecture

1. Flutter mobile application authenticates against FastAPI over HTTPS.
2. FastAPI enforces all validation, authorization and business rules.
3. PostgreSQL stores identity, permissions, customers, rate history, submissions, photo metadata, audit events and durable spreadsheet-sync state.
4. Google Drive stores image bytes; only stable file identifiers and permitted references are stored in PostgreSQL/Sheets.
5. A durable outbox/reconciliation process writes mapped submissions to the existing response tabs. No in-process background task or local Vercel filesystem is treated as durable.
6. Admin operations use audited, explicit correction flows. Employee access is limited server-side to granted form permissions.

## Verified source form behaviour

### Production
- Required: challan number, date, worker (आळेवाले), brick size, the size-specific quantity and cage/pinjare count, kiln number, photograph.
- Brick-size choice branches to 6-inch or 4-inch quantity/cage questions.
- Worker and kiln choices are visible in the supplied PDF export. See `spreadsheet-mapping.md` for the observed choice lists and caveats.

### Sales
- Required: challan number, date, vehicle, customer, brick size, size-specific quantity/kiln, photograph.
- The 6-inch branch asks whether additional 4-inch bricks accompany the sale; this controls whether the 4-inch branch is shown.
- Vehicle, customer and kiln choices are present in the supplied PDF export. The customer list must be treated as a historical snapshot, not the future customer master.

### Worker payment
- Required: date, worker name, payment type, corresponding amount.
- Payment type branches between advance and weekly payment.
- Payment information is optional in the supplied PDF export.

## Current backend identity design

- User accounts are administrator-created; there is no public registration or public admin-creation endpoint.
- Employees have independent production, sales and worker-payment permissions stored as rows, allowing any combination. Administrators bypass employee form permissions.
- Passwords use Argon2 hashing. Access tokens are short-lived JWTs; refresh tokens are random opaque values whose SHA-256 digests are stored server-side and rotated on refresh.
- Refresh rotation uses an atomic conditional update so a token can only be consumed once under concurrent requests.
- Deactivation blocks subsequent authenticated requests and revokes stored refresh tokens. Password reset increments the user's token version and revokes refresh tokens.
- The initial administrator is bootstrapped through a one-time command using server-side environment variables; it refuses when an admin already exists.
- Alembic migrations create identity, customer/rate history, sales, production, worker-payment and spreadsheet-outbox tables. No production database has been provisioned or migrated.

## Customer and rate foundation

- Customers have a stable UUID, unique name and active/inactive status. Deactivation preserves the record and historical references.
- Customer rates are separate rows for 4-inch and 6-inch bricks, each expressed per 1,000 bricks and effective from a business date.
- Rate history is append-only through the API. A new effective date creates a new row; an existing customer/size/date combination is rejected.
- The future sale lookup rule is the latest rate for that customer and brick size whose effective date is on or before the sale date.
- No financial total or rounding is implemented yet. The business rounding policy and whether sales employees see rate previews remain owner decisions.

## Submission and synchronization foundation

- Sales, production and worker-payment records are persisted in PostgreSQL with stable IDs and idempotency keys.
- Sales records snapshot the applicable 4-inch and/or 6-inch rate per 1,000 bricks; totals and rounding are not calculated.
- Each accepted record creates a spreadsheet outbox job in the same database transaction. A failed record insert cannot leave a standalone sync job, and a failed outbox insert rolls back the submission.
- Admins can inspect sync jobs and requeue failed jobs. There is not yet a Google Sheets worker, Drive upload flow or production workbook connection.
- Photo fields remain unimplemented; the forms are not release-complete until secure upload is integrated and required-photo behaviour is enforced.

## Integration and deployment boundaries

No Google Sheets, Google Drive, Vercel or PostgreSQL connector is currently exposed in the connected tool inventory. GitHub repository read/write is available. This is not a blocker for local code and mocked integration work, but live integration requires owner-provisioned access and secrets stored in the relevant server-side secret manager.

Do not request or accept passwords, service-account private keys, database URLs, Vercel tokens or APK signing keys in chat. Use secret-manager invitations or secure out-of-band transfer.

## Open decisions / blockers

1. Obtain the live workbook URL/ID and confirm whether the supplied XLSX is a complete export of the current workbook.
2. Obtain an owner-approved test copy of the workbook for all write tests.
3. Verify exact live tab headers, formulas, named ranges, protections, filters, downstream consumers and whether response tabs are still receiving Google Form submissions.
4. Confirm Google account type and Drive ownership/sharing model; service-account access may require shared-drive or folder sharing.
5. Confirm whether existing Google Forms remain active during transition and whether the app must preserve Google Forms response timestamps.
6. Confirm approved financial rounding and rate effective-date selection semantics.
7. Confirm whether sales employees should see rate/amount previews.
8. Confirm correction behaviour: update original response row, append correction row, or both.
9. Confirm supported Android minimum version and test device matrix.
10. Confirm whether employees need submission history.

## Security and operational constraints

- No secrets or production data in source control or APK.
- No production Sheets writes or production deployment without explicit owner approval.
- Use least-privilege Google API scopes and test credentials/workbook.
- Keep PostgreSQL as durable application and sync state; preserve Sheets compatibility.
- Keep all timestamps in UTC in storage and render local business time in the app.
- Use a stable application submission ID and idempotency keys to prevent duplicate rows.

## Next implementation sequence

- Finish M0 mapping against a safe workbook copy and owner-confirmed semantics.
- M1: create Flutter/FastAPI foundations, environment templates, health endpoint, tests, formatting and CI.
- M2: database migrations, authentication and permission enforcement.
- Continue in the milestone order in `docs/PROJECT_DELIVERABLES.md`.
