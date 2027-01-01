# Red Bricks — Local Testing Guide (PostgreSQL + Android)

This guide covers the **local development deployment only**. It is not a production deployment, and it does not connect to the production Google Sheets workbook or Google Drive folder.

## Verified local environment

- Backend URL (emulator): `http://10.0.2.2:8000`
- Backend URL (LAN / physical device): `http://192.168.2.7:8000` (verify current IP with `ip -br addr` if your network changes)
- API documentation: `http://127.0.0.1:8000/docs` (or `http://192.168.2.7:8000/docs` on the same Wi-Fi)
- Health endpoint: `http://127.0.0.1:8000/health`
- PostgreSQL container: `red-bricks-db` (`postgres:16`, host port `5433`, database `redbricks`, user `redbricks`, volume `red-bricks-pgdata`)
- Local test APK: `dist/red-bricks-test.apk` (release build with LAN API URL and cleartext HTTP enabled for local testing only)

## Start and stop the backend

The backend runs as a **systemd user service** (`red-bricks-api.service`) with linger enabled so it survives terminal closure, logout and reboot.

```bash
# Inspect
systemctl --user status red-bricks-api.service --no-pager
systemctl --user is-active red-bricks-api.service

# Restart after backend code changes
systemctl --user restart red-bricks-api.service

# Stop
systemctl --user stop red-bricks-api.service

# Start
systemctl --user start red-bricks-api.service

# Logs
tail -f ~/development/Red-Bricks/backend/logs/api.log
```

The service reads `backend/.env` via `EnvironmentFile`, so inherited shell variables from other projects (for example `DATABASE_URL` pointing to `sif_aegis`) cannot redirect Red Bricks to another database.

Container management (never remove the existing `red-bricks-pgdata` volume):

```bash
docker start red-bricks-db        # if stopped
docker stop red-bricks-db         # only when intentionally stopping local DB
docker exec red-bricks-db pg_isready -U redbricks -d redbricks
```

Migrations (from `backend/`):

```bash
source .venv/bin/activate
alembic upgrade head
alembic current
```

## Administrator login instructions

The first administrator is created once with the project's guarded bootstrap utility. **No password is stored in this repository, in documentation, or in chat.**

If no administrator exists yet, run this in your own terminal so the password is read through a **hidden prompt**:

```bash
cd ~/development/Red-Bricks/backend && source .venv/bin/activate && \
  set -a && source .env && set +a && \
  read -s -p 'Admin password (>=16 chars): ' ADMIN_PASSWORD && echo && \
  ADMIN_USERNAME=admin ADMIN_DISPLAY_NAME='प्रशासक' python -m app.bootstrap_admin && \
  unset ADMIN_PASSWORD
```

`python -m app.bootstrap_admin` refuses to create a second administrator. To log in on the device, use the username `admin` and the password you entered in the hidden prompt. If you forget it, reset the local database account using the backend's password-reset procedure; do not put the password in shell history.

Employee accounts are created by the administrator inside the English-first app (or through `/api/v1/admin/employees`) with temporary passwords of at least 4 characters.

## Installing the APK

Prerequisites: Android 9+ device or emulator, USB debugging enabled (for `adb`), and the device on the same Wi-Fi as this laptop for LAN testing.

```bash
# Emulator (API_BASE_URL=http://10.0.2.2:8000 is baked into the debug APK)
~/Android/Sdk/platform-tools/adb install -r mobile/build/app/outputs/flutter-apk/app-debug.apk

# Local LAN test release APK (API_BASE_URL=http://192.168.2.7:8000)
~/Android/Sdk/platform-tools/adb install -r dist/red-bricks-test.apk
```

Launch the app from the launcher (`red_bricks`) or:

```bash
~/Android/Sdk/platform-tools/adb shell monkey -p com.redbricks.red_bricks -c android.intent.category.LAUNCHER 1
```

Use the newer Android SDK `adb` (`~/Android/Sdk/platform-tools/adb`); the older system `/usr/bin/adb` can show an emulator as `offline`.

## Configuring the API URL

The API URL is compiled into the APK at build time via `--dart-define=API_BASE_URL=...` (default `http://10.0.2.2:8000`).

- **Android emulator:** `http://10.0.2.2:8000` (special alias for the host loopback).
- **Physical Android device:** `http://<laptop-LAN-IP>:8000`, e.g. `http://192.168.2.7:8000`. Both devices must be on the same Wi-Fi/LAN.

```bash
cd mobile
flutter build apk --debug --dart-define=API_BASE_URL=http://10.0.2.2:8000

# Local LAN test release build (not a production signed release):
RB_ALLOW_CLEARTEXT=true flutter build apk --release \
  --dart-define=API_BASE_URL=http://192.168.2.7:8000
```

`RB_ALLOW_CLEARTEXT=true` opts **this local test build only** into cleartext HTTP so Android allows LAN testing. Standard release builds (including the signed-release workflow) keep `usesCleartextTraffic=false` and require an HTTPS API URL.

## Local E2E testing checklist

Use **test data only** (prefix test names/challans with `E2E-`). Do not enter real customer records or photographs.

### Authentication
- [ ] Admin login succeeds.
- [ ] Invalid password shows an error and does not sign in.
- [ ] Session restores after closing and reopening the app (tokens in Android secure storage).
- [ ] Logout clears the session and requires login again.

### Admin (English-first UI)
- [ ] Employee list loads.
- [ ] Create an employee with a chosen combination of production/sales/worker-payment permissions.
- [ ] Update employee permissions; verify changes apply on the employee's next request.
- [ ] Create, edit and deactivate/reactivate a customer.
- [ ] Add effective-dated 4-inch and 6-inch rates per 1,000 bricks.
- [ ] Review production, sales and worker-payment submissions.
- [ ] Approve/reject with a required reason; audit history is visible.
- [ ] Correct a record with a required reason; before/after audit is visible.
- [ ] Sync-job list shows pending/failed jobs.

### Employee forms
- [ ] Production submission succeeds and returns a unique reference.
- [ ] Sales submission succeeds; only active customers appear in the dropdown; rate snapshot is stored server-side.
- [ ] Worker-payment submission succeeds.
- [ ] Permission isolation: an employee without a permission cannot submit that form (server returns 403).
- [ ] Validation errors (empty required text, negative/zero payment amount, invalid sales quantity/kiln) are shown in English.
- [ ] Idempotent retry of the same submission returns the original record, not a duplicate.

### Offline queue
- [ ] Disable Wi-Fi/airplane mode, submit a form: it is saved to the local pending queue with a clear English status.
- [ ] Restore connectivity, open the dashboard and tap manual sync (or restart the app): pending records sync in order.
- [ ] Verify no duplicate records were created.

### Photos
- [ ] Capture/select a photo and verify compression/upload behaviour when Google Drive is configured.
- [ ] Without Google Drive credentials, the app reports a clear failure (`503 Google Drive photo storage is not configured`) and does not claim the photo was attached.
- [ ] Admin preview/share can only be tested after a live Drive folder and service account are configured.

### Google integrations (currently blocked locally)
- [ ] No `GOOGLE_SERVICE_ACCOUNT_JSON`, `GOOGLE_DRIVE_FOLDER_ID` or `GOOGLE_SPREADSHEET_ID` is configured.
- [ ] Do **not** claim Drive upload or Sheets sync succeeded; outbox jobs remain `pending` and the internal sync worker requires `SYNC_WORKER_SECRET`.

## Troubleshooting

| Symptom | Check / fix |
|---|---|
| `curl http://127.0.0.1:8000/health` fails | `systemctl --user status red-bricks-api.service --no-pager`; inspect `backend/logs/api.log`; `systemctl --user restart red-bricks-api.service` |
| Backend connects to wrong database | Confirm `backend/.env` has `localhost:5433/redbricks` and restart the service; do not rely on inherited shell `DATABASE_URL` |
| `docker ps` shows `red-bricks-db` exited | `docker start red-bricks-db`; check `docker logs red-bricks-db`; never `docker rm -v` the volume |
| Login returns 401/403 | Confirm the account is active; admin bootstrap only runs when no admin exists; employee passwords are set by admin |
| Emulator shows `offline` in `adb devices` | Use `~/Android/Sdk/platform-tools/adb` (SDK 37) instead of `/usr/bin/adb` (34); wait for Android boot (`adb shell getprop sys.boot_completed` = 1) |
| Physical device cannot reach `http://192.168.2.7:8000` | Confirm same Wi-Fi, correct LAN IP, backend listening on `0.0.0.0:8000`, and that UFW/firewall allows TCP 8000 on the LAN interface (requires owner approval to change) |
| Cleartext HTTP blocked on device | Use the `RB_ALLOW_CLEARTEXT=true` local release build or the debug APK; production builds require HTTPS |
| Photo upload returns 503 | Expected without Google Drive service-account credentials; integration is blocked, not a backend bug |
| Sync jobs stay pending | Expected without Google Sheets credentials; the internal worker is secret-protected and no live workbook writes are configured |

## Security notes

- PostgreSQL (`5433`) is bound to Docker's host interface; do not expose it to untrusted networks. Firewall changes are not applied without explicit approval.
- The local test APK is not a production signed release. It uses the debug signing key and permits cleartext HTTP for local LAN testing.
- Never commit `.env`, keystores, service-account JSON, passwords or JWT secrets.
