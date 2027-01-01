# Neon and Vercel migration — in progress

Owner authorized migration from local PostgreSQL/systemd to Neon/Vercel with no local runtime dependency. No cloud database or backend deployment has been created yet; connected Neon and Vercel account access is required. Do not mark this complete based on repository configuration alone.

## Verified starting point

Local branch feat/m1-foundation with existing changes preserved. Local database at migration 0009_google_login. Five operational records: two production, one sale, two worker payments. All five outbox jobs synced and all five remote rows match the adapter values (Google date serials normalized for comparison).

The response copy is 1grFfXl8WnXTN0m-nlXo8ZkyP8kJ2gGyJCpitzR35Gcc. Original workbook must never be modified. Blank template rows obscured responses: production rows 2–287, sales 2–447, payment 2–346. Those empty rows are now hidden, not deleted or moved. Existing record coordinates and formula references are unchanged. Production entries visually verified below header at normal zoom.

## Prepared changes

Vercel ignores local .env, OAuth files, .secrets, dumps, SQL backups, logs and built APKs. GOOGLE_OAUTH_CREDENTIALS_JSON supports the authorized-user JSON as a secret environment value without a local file. Local credential-file configuration still works. Targeted credential and Vercel-entrypoint tests pass.

## Required cutover sequence

1. Connect owner Neon and Vercel accounts; inspect existing projects and plans. Use dedicated Red Bricks resources and do not change unrelated projects or incur unapproved charges.
2. Create/select empty Neon database. Use direct TLS connection for migration/restore and pooled TLS connection for Vercel. Take a fresh private local dump. Freeze local writes only during final copy; preserve the local database as rollback backup.
3. Restore schema/data without ownership/ACL changes. Verify migration version and per-table counts including identities, permissions, site rates, photos, refresh sessions, audit and outbox. Never replay already-synced rows.
4. Deploy the current working tree to Vercel with DATABASE_URL, JWT_SECRET, Google login client ID, response-copy ID, live_copy layout, Drive folder, OAuth JSON and worker secret stored as secret configuration. Do not upload .env or local credential files.
5. Replace systemd sync with a cloud worker schedule. The existing repository workflow can call the protected sync endpoint every five minutes, but its GitHub secrets and default-branch availability must be verified. Vercel Hobby cron is limited to daily frequency; do not silently substitute a daily sync for the expected five-minute behavior. Select the available cloud scheduling method after plan/account inspection.
6. Verify public HTTPS health, authentication, Google linking/login, photo upload/download, each form, exact Sheet rows and unchanged formulas. Verify retry does not duplicate.
7. Build a new APK using the verified public HTTPS URL with cleartext disabled, same signing certificate and higher version code. Install/test on an authorized device.
8. Once cloud operation and mobile access work, stop/disable local API and sync timer. Retain rollback backups; do not delete local data without separate authorization.

## Remaining durability constraint

Backend Google OAuth currently belongs to an External Testing consent app. Its refresh authorization expires after seven days under Google's testing rules. Resolve consent publishing/verification with the owner before claiming uninterrupted cloud operation. The employee 30-day session is separate from this Google storage grant.
