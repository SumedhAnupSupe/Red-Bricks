# Red Bricks — Project Deliverables & Implementation Plan

> **Project:** Internal Android business application  
> **Repository:** [SumedhAnupSupe/Red-Bricks](https://github.com/SumedhAnupSupe/Red-Bricks)  
> **Frontend:** Flutter / Dart  
> **Backend:** FastAPI / Python on Vercel  
> **Database:** Managed PostgreSQL  
> **Operational records:** Existing Google Sheets workbook  
> **Photographs:** Google Drive  
> **UI language:** English first; Marathi and English data entry
> **Distribution:** Signed Android APK  
> **Status:** Active implementation on `feat/m1-foundation`; see `docs/engineering-status.md` for verified implementation and CI evidence.

**Current implementation snapshot:** Authentication and flexible permissions, three employee forms, admin employee/customer/rate management, audited record review/corrections, offline JSON submission queue, camera/gallery photo upload, PostgreSQL outbox, Google Drive and Google Sheets adapters, and a scheduled one-job sync worker are implemented. Live Google credentials, approved test resources, Vercel deployment, device QA and signed release packaging remain outstanding.

---

## Owner update — 2027-01-01

English-first UI replaces the earlier Marathi-first requirement. Text entry accepts Marathi and English; original form choices and spreadsheet values remain compatible. Password creation/reset minimum is 4 characters. Each new login lasts 30 days, with short-lived access tokens and refresh rotation that preserves the original session deadline. Existing passwords are unchanged.

## 1. Project objective

Build an Android application that replaces the three existing employee Google Forms while preserving the current Google Sheets-based operating process.

The first release includes:
- Production, sales and worker-payment forms.
- Flexible employee permissions: one employee can access one, two or all three forms.
- An administrator experience for reviewing and correcting records.
- Customer management, customer-specific rates and active/inactive status.
- Photograph upload and WhatsApp sharing from the admin record view.
- Integration with the existing spreadsheet and its current response tabs.

**Compatibility principle:** Existing spreadsheet consumers, formulas, summary tabs, headers and column order must not be disrupted. Do not restructure the workbook unless a separately approved change requires it.

## 2. Confirmed decisions

| Area | Decision |
|---|---|
| Mobile frontend | Flutter / Dart |
| Backend | Python / FastAPI |
| Hosting | Vercel |
| Database | Managed PostgreSQL |
| Operational data destination | Existing Google Sheets workbook |
| Image storage | Google Drive |
| Employee access | Flexible multiple form permissions |
| Admin | Separate privileged role |
| Customer rates | Customer-specific |
| Rate unit | Per 1,000 bricks, separate 4-inch and 6-inch rates |
| Customer status | Active / inactive |
| Distribution | Direct Android APK |
| UI language | English first; Marathi and English data entry |
| Source control | This GitHub repository |

### 2.1 Architecture constraints

1. Flutter must never contain Google service-account credentials, database credentials or JWT signing secrets.
2. FastAPI is authoritative for authentication, authorization, validation, rate calculation and spreadsheet writes.
3. PostgreSQL stores application master data, submission metadata, audit history and synchronization state.
4. Google Sheets remains the operational record destination. Do not silently replace the current spreadsheet process.
5. Google Drive stores photographs. Store the Drive file ID and the appropriate link/reference in application data and the mapped spreadsheet field.
6. Vercel functions are stateless. Do not depend on local disk persistence, an always-running worker or an in-process background task.
7. Use durable synchronization state and idempotent retry logic so a Sheets failure is visible and recoverable.
8. Respect Vercel request-size and execution limits. The current app compresses images on-device and caps them at 3 MB; FastAPI streams them to Drive using the Drive API resumable upload interface. Larger files require a future direct-upload flow.
9. Do not make the entire Drive folder public just to enable sharing. Admin photo preview/open and native Android share-sheet integration remain release deliverables.
10. Treat the existing workbook as production data: integration tests must use a copy first.

## 3. Users, roles and permissions

### 3.1 Roles

- **Admin:** Full access to employee management, permissions, all operational records, customers, rates, corrections, audit history and photo sharing.
- **Employee:** Access only to the form modules granted to that account. Multiple permissions are allowed.

### 3.2 Permission matrix

| Capability | Employee with relevant permission | Admin |
|---|---:|---:|
| Submit production form | Yes | Yes |
| Submit sales form | Yes | Yes |
| Submit worker-payment form | Yes | Yes |
| View all submissions | No | Yes |
| Correct an existing submission | No | Yes |
| Create/edit customers and rates | No | Yes |
| Activate/deactivate customers | No | Yes |
| Manage employee accounts and permissions | No | Yes |
| View/share submitted photographs | No | Yes |
| View sync status and audit history | No | Yes |

Backend authorization is mandatory on every protected endpoint. Hiding a Flutter screen is not a security control.

### 3.3 Account administration deliverables

- Admin-controlled employee creation, activation and deactivation.
- Secure password setup/reset process.
- Assignment of any combination of production, sales and worker-payment permissions.
- Permission changes enforced on subsequent API requests.
- No public employee self-registration.
- Safe initial admin bootstrap; no public admin-creation endpoint.

## 4. Functional workstreams and deliverables

### A. Project foundation and engineering setup

**Deliverables**
- Monorepo with separate mobile, backend and docs areas.
- Local, test/staging and production configuration conventions.
- FastAPI health endpoint and Flutter app bootstrap.
- Formatting, linting and test commands.
- Environment-variable template containing names/placeholders only.
- Consistent API error format and request logging with sensitive-data redaction.
- Git branching and pull-request workflow.

**Acceptance criteria**
- A developer can run backend and app locally using documented instructions.
- No credentials or real customer data are committed.
- Health endpoint responds successfully.
- A debug APK can be installed on a test device.

### B. Backend, database and authentication

**Deliverables**
- FastAPI application with routes initially under /api/v1.
- PostgreSQL schema and Alembic migrations.
- Models for users, permissions, customers, rates, submissions, form-specific records, photos and audit logs.
- Password hashing and access-token authentication.
- Backend role/permission dependencies.
- Input validation, consistent errors and pagination for admin lists.
- Initial admin bootstrap procedure.

**Minimum data model**
- users
- permissions
- user_permissions
- customers
- customer_rates — effective-dated rate history
- submissions — submission ID, form type, creator, timestamps, sync state and spreadsheet row reference
- Form-specific production, sales and worker-payment records
- photos — Drive file ID, MIME type, metadata and owning submission
- audit_logs

**Acceptance criteria**
- Active users can log in; disabled users cannot.
- An employee can access every assigned form and no unassigned form.
- Admin-only endpoints reject employee accounts.
- Database migrations can create and upgrade a clean database.
- Passwords are never stored in plaintext.

### C. Customer and rate management

**Deliverables**
- Marathi customer list and detail screens.
- Create/edit customer workflows.
- Customer-specific 4-inch and 6-inch rates, each per 1,000 bricks.
- Active/inactive status.
- Effective-dated rate history and audit trail.
- Sales-form dropdown populated from active customers.
- Historical customer references retained after deactivation.

**Business rules**
- Only active customers appear for new sales.
- Deactivation does not delete the customer or alter historical sales.
- A rate change creates a new rate-history record; it does not rewrite old rates.
- Each sale stores a snapshot of the applicable 4-inch and 6-inch rates.
- Use decimal arithmetic for monetary calculations, not binary floating point.

Calculation:

    line_amount = quantity_in_bricks / 1000 × rate_per_1000
    total_sale_amount = 4_inch_line_amount + 6_inch_line_amount

The business must approve the rounding rule before totals are used in reporting or invoices. Do not assume new rate/amount columns can be added to the existing spreadsheet without checking its headers, formulas and downstream consumers.

**Acceptance criteria**
- Admin can create, edit, activate and deactivate customers.
- Active customers become available in the sales form after refresh.
- Inactive customers cannot be selected for new sales.
- Rate history is preserved.
- Historical sales retain the rate snapshot used at submission time.

### D. Employee production form

**Deliverables**
- Marathi production form matching the current Google Form's meaning and required/optional behaviour.
- Reproduce verified fields such as challan number, date, worker/आळेवाले, brick size (4-inch/6-inch), quantity/cage information, kiln number and photograph.
- Validation and Marathi error messages.
- Camera capture or gallery selection.
- Submission confirmation and unique submission reference.

**Acceptance criteria**
- Required fields are validated in Flutter and independently in FastAPI.
- A valid entry maps to the correct existing production response tab.
- Invalid or unauthorized submissions do not reach Sheets.
- Photo-upload and spreadsheet-sync failures are distinguishable.

### E. Employee sales form

**Deliverables**
- Marathi sales form matching the current sales Google Form.
- Reproduce verified fields such as challan number, date, vehicle number, customer, brick size and quantities, kiln number, additional 4-inch brick information and photograph.
- Active-customer dropdown.
- Backend retrieval of the rate effective on the sale date, according to the approved rate-selection rule.
- Optional rate/amount preview, subject to confirmation of the desired employee workflow.
- Rate snapshot stored with the sale in PostgreSQL.
- Submission confirmation and sync status.

**Acceptance criteria**
- Employee can select active customers only.
- Backend independently checks customer status and rate; it never trusts a client-supplied rate.
- Correct rate snapshot and calculated amounts are retained in the app database.
- Existing sales-sheet columns are populated without changing their meaning or order.
- New financial columns in Sheets require explicit approval after formula/downstream review.

### F. Employee worker-payment form

**Deliverables**
- Marathi worker-payment form matching the existing Google Form.
- Reproduce verified fields such as date, worker name, payment type (advance/weekly payment), amount and remarks/payment information.
- Numeric and required-field validation.
- Submission confirmation and unique reference.

**Acceptance criteria**
- Valid entries map to the correct existing worker-payment response tab.
- Invalid or negative amounts are rejected unless the business explicitly approves an adjustment workflow.
- Admin can view the submitted record.

### G. Photograph and Google Drive integration

**Implemented foundation:** Camera/gallery selection, on-device JPEG compression, 3 MB validation, authenticated multipart upload, idempotent Drive upload API, PostgreSQL photo metadata, authorized photo retrieval, admin preview and native Android share sheet are implemented. The Google Drive adapter is tested with a fake provider; live Drive access is not configured.

**Remaining deliverables**
- Google Drive integration and designated application folder.
- File naming convention based on submission ID and form type; avoid sensitive customer details in filenames.
- Client-side compression and file-type/size validation.
- Current server-side resumable upload is limited to compressed images under 3 MB; a direct-upload flow is optional future hardening.
- Drive file ID and metadata stored in PostgreSQL.
- Photo reference written to the mapped spreadsheet column.
- Live Drive folder permission validation on approved test resources.

**Acceptance criteria**
- Authorized employees can attach photographs.
- A photo is not considered attached until upload is confirmed.
- Admin can preview the authorized photo and invoke Android sharing; WhatsApp appears when installed and available.
- The entire Drive folder is not made public.
- Failed/abandoned uploads can be identified and safely cleaned up.

### H. Google Sheets integration and reliability

**Implemented foundation:** Exact response-tab mapping, header preflight, Google Sheets append adapter, secret-protected one-job worker endpoint, scheduled GitHub Actions trigger, durable outbox and `manual_review` safety state are implemented and covered by fake-provider tests. Live spreadsheet writes have not been enabled.

**Remaining deliverables**
- Server-side Google API authentication using an approved service-account or OAuth model.
- Configuration for the existing spreadsheet ID and exact tab names.
- Explicit field-to-column mappings for all three response tabs.
- Append operation for new entries.
- Owner-approved correction strategy. Until approved, records with an existing spreadsheet row are blocked for manual reconciliation; the worker never overwrites or blindly appends a corrected duplicate.
- Durable sync states such as pending, synced and failed.
- Idempotency key/unique submission ID in PostgreSQL; ambiguous remote append outcomes are moved to manual review rather than blindly retried.
- Safe retry/reconciliation operation.
- Admin visibility into synchronization failures.
- Integration tests against a copy of the workbook.

**Acceptance criteria**
- Entries appear in the correct existing response tabs.
- Headers, column order, formulas and summary tabs remain unchanged.
- Retrying does not create duplicate rows.
- A Sheets outage does not silently lose a submission; failures remain visible in the outbox.
- A record is not marked fully synced until the Sheets write is confirmed and a returned range is stored.
- Corrections to already-synced rows are blocked until an owner-approved reconciliation strategy exists.
- Normal submissions never clear or rewrite an entire worksheet.

**Reliability note:** A transactional PostgreSQL outbox and secret-protected one-job worker endpoint are implemented. A GitHub Actions schedule triggers the endpoint every five minutes once its repository secrets and the Vercel environment are configured. Only definitive API rejections can be retried; ambiguous writes and corrections to existing rows require admin reconciliation. No live spreadsheet ID or credentials are configured.

### I. Admin mobile experience

**Deliverables**
- Marathi admin dashboard.
- Recent submissions across all three modules.
- Filterable/paginated record lists by date, form type, employee and relevant business fields.
- Record detail with photograph access.
- Read-only review as the default.
- Explicit correction workflow requiring a reason.
- Sync status and safe retry action.
- Customer and rate management.
- Employee account and permission management.
- Audit history for administrative changes.

**Acceptance criteria**
- Admin can view all three record categories.
- Admin can filter and open a record.
- Admin can share a photograph using Android's native share sheet.
- Admin corrections require confirmation and are audited.
- Admin can distinguish pending, synced and failed submissions.
- Employee accounts cannot access admin screens or endpoints.

### J. Marathi localization and usability

**Deliverables**
- Marathi labels, buttons, navigation, hints, validation and status messages.
- Correct Devanagari rendering on supported Android devices.
- Consistent date, quantity and currency formatting.
- Loading, empty, network-error and retry states.
- Readable layouts and accessible tap targets.
- Confirmation dialogs for consequential admin actions.

**Acceptance criteria**
- Employee workflows can be completed in Marathi, apart from unavoidable system-level labels.
- No clipped or missing Devanagari glyphs on agreed test devices.
- Validation messages identify the field and explain the correction in Marathi.

### K. Testing, security and quality

**Deliverables**
- Backend unit tests for calculations, validation, permissions and customer status.
- API integration tests for all three forms.
- Sheets tests using a workbook copy.
- Drive upload and access tests.
- Flutter widget tests for important screens and validation.
- End-to-end tests for employee login, submission and admin review.
- Failure tests for duplicate submission, interrupted upload, Sheets outage and retry.
- Dependency and secret-handling review.
- Production checklist and known-limitations register.

**Release-blocking checks**
- No employee privilege escalation or cross-customer/submission data exposure.
- No duplicate Sheets row after retry.
- No silent data loss after a confirmed submission.
- No accidental changes to existing formulas or unrelated tabs.
- No credentials in the APK, repository or client logs.
- Admin edits are auditable.

### L. Deployment and APK release

**Deliverables**
- Vercel project configuration for FastAPI.
- Production PostgreSQL instance and migration procedure.
- Google API credentials with least-privilege access.
- Hosting environment variables configured outside source control.
- Production API URL configured through Flutter build-time configuration.
- Signed release APK and signing-key backup procedure.
- Version number and release notes.
- Employee installation instructions in Marathi.
- Admin setup and operational runbook.
- Backup, restore and credential-rotation procedures.

**Acceptance criteria**
- Production API uses HTTPS.
- Release app points to the production API.
- APK installs on agreed Android versions/devices.
- Signing key is not committed to Git.
- Deployment is repeatable from documented instructions.
- Backend/database recovery or rollback procedure exists.

---

## 5. Milestones and exit gates

Work should follow dependency order. A screen that merely renders is not a completed feature.

| Milestone | Scope | Exit gate |
|---|---|---|
| M0 — Discovery and compatibility | Verify live forms, workbook, headers, formulas, photo behaviour and Google permissions | Approved field/column mapping and integration test workbook |
| M1 — Foundation | Repo structure, FastAPI, Flutter bootstrap, PostgreSQL, migrations, CI basics | Backend and app run locally; clean DB migration succeeds |
| M2 — Identity and admin setup | Login, employee accounts, flexible permissions, authorization | Permission tests pass for every role/module combination |
| M3 — Customer master | Customers, active status, customer rates and rate history | Customer lifecycle and rate-history tests pass |
| M4 — Operational forms | Production, sales and worker-payment forms and APIs | Form validation and backend tests pass |
| M5 — Google integration | Drive upload, Sheets mapping, idempotency, retry and reconciliation | All forms pass against workbook copy without formula damage |
| M6 — Admin operations | Record review, correction, audit, photo sharing and sync visibility | Admin end-to-end scenarios pass |
| M7 — Hardening and release | Marathi QA, security, device tests, deployment, signed APK and docs | Release checklist passes and APK is installable |

### Definition of Done for every feature

A feature is done only when:
- UI and API implementation are complete.
- Authorization and validation are enforced server-side.
- Loading, success, failure and retry states are handled.
- Automated tests cover normal and important failure paths.
- Marathi user-facing text is reviewed.
- No secrets or production personal data are committed.
- Documentation is updated.
- The change is reviewed and merged through a pull request.

---

## 6. Proposed repository structure

~~~text
Red-Bricks/
├── mobile/                         # Flutter Android application
│   ├── lib/
│   │   ├── app/
│   │   ├── core/
│   │   │   ├── config/
│   │   │   ├── networking/
│   │   │   ├── auth/
│   │   │   ├── localization/
│   │   │   └── theme/
│   │   ├── features/
│   │   │   ├── authentication/
│   │   │   ├── dashboard/
│   │   │   ├── production/
│   │   │   ├── sales/
│   │   │   ├── worker_payments/
│   │   │   ├── customers/
│   │   │   ├── admin_records/
│   │   │   └── employees/
│   │   └── main.dart
│   ├── test/
│   └── pubspec.yaml
│
├── backend/
│   ├── app/
│   │   ├── api/v1/
│   │   ├── core/
│   │   ├── db/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── services/
│   │   ├── integrations/
│   │   │   ├── google_sheets.py
│   │   │   └── google_drive.py
│   │   └── main.py
│   ├── migrations/
│   ├── tests/
│   └── pyproject.toml
│
├── docs/
│   ├── PROJECT_DELIVERABLES.md
│   ├── architecture.md
│   ├── database-schema.md
│   ├── spreadsheet-mapping.md
│   ├── api-specification.md
│   ├── deployment.md
│   └── user-guide-mr.md
│
├── .gitignore
└── README.md
~~~

This is a target layout. Introduce directories as their workstream begins rather than creating empty placeholder packages everywhere.

---

## 7. Initial API surface

Exact schemas will be finalized after the live form and spreadsheet mapping is verified.

| Area | Planned endpoints |
|---|---|
| Authentication | POST /api/v1/auth/login, POST /api/v1/auth/refresh, GET /api/v1/auth/me |
| Employee administration | GET/POST /api/v1/admin/users, PATCH /api/v1/admin/users/{id} |
| Customer management | GET/POST /api/v1/customers, GET/PATCH /api/v1/customers/{id} |
| Customer rates | GET/POST /api/v1/customers/{id}/rates |
| Production | POST /api/v1/production, GET /api/v1/admin/production |
| Sales | POST /api/v1/sales, GET /api/v1/admin/sales |
| Worker payments | POST /api/v1/worker-payments, GET /api/v1/admin/worker-payments |
| Photos | POST /api/v1/photos (authenticated multipart upload) |
| Admin records | Record detail, correction and audit-history endpoints |
| Synchronization | GET /api/v1/admin/sync-jobs, retry/resolve endpoints and secret-protected POST /api/v1/internal/sync/run |
| Health | GET /health |

All admin endpoints require admin authorization. Employee submission endpoints require the matching form permission.

---

## 8. Discovery items to verify before implementation

These items must not be guessed:

1. Access to the live Google spreadsheet, spreadsheet ID, exact tab names and current headers.
2. Exact live form questions, required fields, dropdown values and conditional logic for all three forms.
3. Existing formulas, summary tabs, downstream reports and any dependency on row order or specific columns.
4. Whether Google Forms currently stores photo links in Drive and what permissions are needed to view them.
5. Google account type and approved Drive upload ownership/authentication model (service account, shared drive or OAuth).
6. Whether the sales form should display rates and calculated amounts, or store rates only for future reporting.
7. Business-approved rounding rule for fractional quantities and currency.
8. Whether admin corrections update the original response row, append a correction record, or both. Until approved, existing synced rows are not changed and are moved to manual review.
9. Supported Android versions and employee devices.
10. Whether employees need submission history or only form submission.

**No production spreadsheet write until mapping has been checked against a copy and approved.**

---

## 9. Out of scope for the first release

Defer unless separately approved:
- Sales analytics dashboard, charts and profit reports.
- Inventory forecasting and stock management.
- Automated invoice generation.
- Payment gateway or online collections.
- Customer-facing login/app.
- iOS release.
- Full offline-first drafts and offline photo-upload queueing; submitted JSON records are queued durably, while photo upload currently requires connectivity.
- WhatsApp Business API automation or automatic messaging.
- Migration of historical Google Forms data into PostgreSQL.
- Replacing the existing Google Sheets reporting process.

The first release establishes reliable data capture and administration. Camera/gallery capture, Drive photo upload, photo preview and native sharing are implemented; offline photo queueing remains deferred. Sales overview/reporting can follow using customer, rate and sales data.

---

## 10. Risks and mitigations

| Risk | Mitigation |
|---|---|
| Workbook formulas or reports break | Test against a copy; write only to verified response tabs; preserve headers and formulas |
| Vercel function times out/terminates | Keep requests bounded; durable sync state and idempotent retry; no in-process worker dependency |
| Duplicate row after network retry | Unique submission ID and idempotent Sheets reconciliation |
| Photo exceeds serverless body limit | Compress on device and use resumable/direct-to-Drive upload |
| Photo inaccessible to admin/WhatsApp recipient | Define permissions and sharing behaviour; test on real Android devices |
| Rate change alters historical calculations | Effective-dated rates and per-sale snapshots |
| Employee accesses unauthorized form | Backend permission enforcement on every request |
| Admin correction loses original information | Audit log with actor, time, reason and before/after values |
| Secrets leak into Git/APK | Server-side secret storage, placeholder env template, secret scanning and signing-key protection |

---

## 11. Release acceptance checklist

### Employee
- [ ] Employee can sign in securely.
- [ ] Employee sees only assigned forms.
- [ ] Employee with multiple permissions can use each assigned form.
- [ ] All three forms reproduce verified existing behaviour in Marathi.
- [ ] Required fields and photographs are validated.
- [ ] Submission status is clear and duplicate submissions are prevented.

### Admin
- [ ] Admin can view all three record categories.
- [ ] Admin can search/filter and inspect records.
- [ ] Admin can correct a record with a reason and audit history.
- [ ] Admin can create/edit/activate/deactivate customers.
- [ ] Admin can manage customer-specific 4-inch and 6-inch rates per 1,000 bricks.
- [ ] Admin can manage employee accounts and multiple permissions.
- [ ] Admin can open and share photographs through Android sharing.
- [ ] Admin can identify and recover failed Sheets synchronization.

### Integrations and release
- [ ] Existing spreadsheet tabs and column mappings are verified.
- [ ] Existing formulas and summary tabs remain intact.
- [ ] Drive upload and access permissions are tested.
- [ ] Sheets retry is idempotent.
- [ ] Production secrets are absent from source control and APK.
- [ ] Backend is deployed over HTTPS.
- [ ] Signed release APK installs and works on agreed devices.
- [ ] Deployment, backup and recovery instructions are available.

---

## 12. Immediate next actions

1. Obtain an owner-approved copy of the current workbook and a dedicated Drive test folder.
2. Configure Google service-account credentials, spreadsheet ID, Drive folder ID and worker secret securely in Vercel; configure matching GitHub repository secrets for the scheduled worker.
3. Validate uploads and all three Sheets tab mappings against those test resources; do not use the uploaded source XLSX as a write destination.
4. Obtain owner approval for how corrections to already-synced rows should be represented; the admin manual-review resolution flow is implemented and CI-tested.
5. Perform real-device QA for camera/gallery capture, photo preview and Android native sharing.
6. Configure the Vercel preview project and managed PostgreSQL, apply migrations, and rehearse backups/restore against non-production data.
7. Configure a secure Android signing-key workflow and create a signed release APK only after production configuration and acceptance checks are approved.

**Planning status:** This document defines intended scope and acceptance criteria. The implementation snapshot above is backed by the engineering status and CI records, but no production deployment or live Google integration is claimed.


## Owner-approved amendment — customer sites (2027-01-01)

A customer may have multiple sites. Each site has its own effective-dated 4-inch and 6-inch rates per 1,000 bricks. New app sales select customer then site and snapshot the site name and applicable rates. Administration supports site creation, renaming and activation. Existing sales and customer-level rates are preserved. The response workbook retains its columns: its Customer cell contains “Customer — Site”, as explicitly selected by the owner. Live export verification remains pending Google authorization.
