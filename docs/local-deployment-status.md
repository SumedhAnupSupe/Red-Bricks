# Red Bricks — Local Deployment Status

**Updated:** 2026-12-31  
**Branch:** `feat/m1-foundation`  
**Scope:** Local PostgreSQL + local FastAPI + locally built Android APK for device QA. **No production deployment, no production Google writes.**

## Environment

| Component | Verified state |
|---|---|
| Python | 3.12.13 (`~/.local/bin/python3.12`) |
| uv | 0.12.3 |
| Flutter | 3.50.4 stable (`~/development/tools/flutter`), Dart 3.14.4 |
| Android SDK | `~/Android/Sdk`, platform `android-36.1`, build-tools `36.1.0`; `ANDROID_HOME`/`ANDROID_SDK_ROOT` and SDK tools persisted in `~/.bashrc`; Android licenses accepted |
| Java | Android Studio JBR 25.0.4.1 (used by Flutter/Gradle); system OpenJDK 17 |
| Docker | 29.7.2 |
| PostgreSQL | `red-bricks-db` (`postgres:16`), host port `5433`, DB `redbricks`, user `redbricks`, volume `red-bricks-pgdata` preserved, PostgreSQL 16.16 |
| LAN IP | `192.168.2.7` (`wlp3s0`, verified with `ip -br addr`) |

## Configuration safety

- `backend/.env` is authoritative for local development: `app/core/config.py` now gives the local dotenv source priority over inherited shell environment variables when `.env` exists. This prevents an inherited `DATABASE_URL` (e.g. from another project's `.bashrc`) from silently redirecting Red Bricks. Deployed environments without `.env` continue to use process environment variables.
- Effective local database URL: `postgresql+psycopg://...@localhost:5433/redbricks` (username `redbricks`, password kept in `backend/.env` and never printed).
- `sif_aegis` database was not touched.

## Backend service

- Persistent systemd user service: `~/.config/systemd/user/red-bricks-api.service`, enabled with `loginctl enable-linger` (survives logout and reboot, restarts on failure).
- Listens on `0.0.0.0:8000`; logs at `backend/logs/api.log`.
- `GET /health` → `200 {"status":"ok","service":"red-bricks-api"}`, `GET /docs` → `200`, `POST /api/v1/auth/login` with invalid credentials → `401 {"detail":"Invalid credentials"}`, LAN `http://192.168.2.7:8000/health` → `200`.
- Service management commands:

```bash
systemctl --user status red-bricks-api.service --no-pager
systemctl --user restart red-bricks-api.service
systemctl --user stop red-bricks-api.service
systemctl --user start red-bricks-api.service
tail -f ~/development/Red-Bricks/backend/logs/api.log
```

## Migrations and checks

- `alembic upgrade head` / `alembic current`: `0007_photo_assets (head)`.
- `uv pip install -e ".[dev]"`: success.
- `pytest -v`: **55 passed** (53 existing + 2 new settings-precedence security tests), 2 non-failing deprecation warnings.
- `ruff check --fix --unsafe-fixes . && ruff check .`: **All checks passed** (auto-fixes applied to pre-existing formatting/import ordering; `pytest -q` re-run: 55 passed).
- `flutter pub get`: success.
- `dart format lib test` / `dart format --output=none --set-exit-if-changed lib test`: clean.
- `flutter analyze`: **No issues found** (analysis options updated for Dart 3.14 formatter conflict).
- `flutter test`: **11 passed**.
- `flutter doctor -v`: no actionable issues; duplicate `adb` warning resolved for this shell by putting `~/Android/Sdk/platform-tools` first in PATH (older `/usr/bin/adb` version 34 can report an Android 16 emulator as `offline`).

## APK

- Debug APK: `mobile/build/app/outputs/flutter-apk/app-debug.apk` (154 MB), built with `--dart-define=API_BASE_URL=http://10.0.2.2:8000`; INTERNET permission verified in manifest; cleartext HTTP enabled for debug builds only.
- Local LAN test release APK: `dist/red-bricks-test.apk`, built with `RB_ALLOW_CLEARTEXT=true flutter build apk --release --dart-define=API_BASE_URL=http://192.168.2.7:8000`.
  - Size: `56,805,558 bytes` (55 MB), signed with the **debug key** (not a production signed release).
  - SHA-256: `0bcda47993df6deb018eeb1cce8efb77b10fa5225e0cafdf734a351ec25f77d7`
  - `RB_ALLOW_CLEARTEXT=true` is used only for this local LAN test build; default release builds (including the protected signed-release workflow) keep `usesCleartextTraffic=false` and require an HTTPS API URL.
- Android networking: INTERNET permission added to `mobile/android/app/src/main/AndroidManifest.xml`; cleartext opt-in controlled by `manifestPlaceholders["usesCleartextTraffic"]` in `mobile/android/app/build.gradle.kts`, defaulting to `false` for release and `true` for debug.

## Completed vs blocked E2E tests

See `docs/local-testing-guide.md` for the full checklist and commands.

### Executed and passed (real local backend/database)
- `GET /health` → `200 {"status":"ok","service":"red-bricks-api"}` on `127.0.0.1:8000` and `192.168.2.7:8000`.
- `GET /docs` → `200`.
- `POST /api/v1/auth/login` with invalid credentials → `401 {"detail":"Invalid credentials"}` (database authentication path exercised).
- Systemd user service restart verified; `/health` returned `200` immediately after restart.
- `alembic upgrade head` / `alembic current` → `0007_photo_assets (head)`.
- `pytest -v`: **55 passed**, `ruff check .`: clean, `flutter analyze`: no issues, `flutter test`: **11 passed**.
- APK install verified on Android 16 emulator (`Medium_Phone_API_37.0`, SDK `adb` 37.0.3): both `app-debug.apk` and `dist/red-bricks-test.apk` installed with `Success`.

### Failed / unstable
- **Android 16 emulator app launch:** Launching `com.redbricks.red_bricks` on the emulator caused `qemu-system-x86_64-headless` to terminate with `Illegal instruction (core dumped)` (exit 132) across several configurations (default KVM, TCG `-accel off`, `-cpu qemu64`). Installation succeeded, but in-app UI launch could not be verified on this host; real-device QA remains required. This is an emulator/host toolchain failure, not an APK install failure.

### Blocked by external dependencies / owner actions
- **Administrator login and all authenticated E2E flows:** No administrator exists in `localhost:5433/redbricks` at the end of this session (0 admins). Owner opted to run the hidden-prompt bootstrap later and stop authenticated E2E. Admin login, employee/customer/rate management, form submissions, permission isolation, offline-queue sync via the real API, review/correction and sync-job visibility were **not executed** against the live backend.
- **Google Drive photo upload/preview/share:** No `GOOGLE_SERVICE_ACCOUNT_JSON` or `GOOGLE_DRIVE_FOLDER_ID`. API returns `503 Google Drive photo storage is not configured`; the app must show a clear failure rather than claiming a photo was attached.
- **Google Sheets outbox sync:** No `GOOGLE_SPREADSHEET_ID`, service account or `SYNC_WORKER_SECRET`. Outbox jobs remain unprocessed; the internal worker is secret-protected. No production sheet or Drive folder was accessed.
- **Physical-device LAN firewall rule:** UFW is active and sudo credentials were not supplied; no firewall change was made. If a physical device cannot reach `192.168.2.7:8000`, the owner must approve adding a scoped rule for TCP 8000 from the LAN.
- **Production signed APK / Vercel deployment:** Requires owner-provided signing secrets, production database and HTTPS API URL. Not attempted.

## Important limitations

- A laptop-hosted backend is reachable only while the laptop is powered, connected to the same LAN, and the service/Docker container are running. **It is not publicly available on the internet.**
- Debug-key-signed release APK is for local QA only; distribution to employees requires the separately signed production APK.
- Offline JSON submission queueing is verified by Flutter unit/widget tests; offline photo upload remains out of scope (binary photo bytes are not queued).
