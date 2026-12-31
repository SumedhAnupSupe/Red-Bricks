# Red Bricks — Flutter mobile app

The employee application is being implemented in Flutter. Current screens include Marathi sign-in, permission-aware navigation and initial production, sales and worker-payment submission forms.

## Requirements

- Flutter stable (Dart SDK 3.5 or newer)
- Android SDK for device builds

## Run locally

From this directory:

~~~bash
flutter pub get
flutter run --dart-define=API_BASE_URL=http://10.0.2.2:8000
~~~

The default API URL points to the Android emulator host bridge. For a physical Android device, pass the development machine's LAN address and ensure the device can reach the API:

~~~bash
flutter run --dart-define=API_BASE_URL=http://192.168.1.10:8000
~~~

Replace the example address with the development machine's reachable address. Production builds must use the deployed HTTPS API URL.

## Checks

~~~bash
dart format lib test
flutter analyze
flutter test
~~~

## Security and current limitations

- Access and refresh tokens are stored with flutter_secure_storage; refresh tokens are rotated by the backend.
- The mobile client does not contain Google credentials, database credentials or signing secrets.
- Form permissions are enforced by the backend; the home screen also hides modules the account cannot access.
- The initial forms submit to the API and display a success/error result. Transport failures are now queued in encrypted secure storage with their original idempotency keys and retried in order after the next successful sign-in/session restore; this implementation is awaiting Flutter CI verification.
- Local editable form drafts, photo capture/upload, admin mobile screens and Android release signing are not implemented yet.
- All three form dates have editable date pickers.
- The Android platform runner has not yet been generated in this repository. Generate it with flutter create --platforms android . from this directory before building an APK, then review application ID, SDK levels, permissions and signing configuration.

Do not use a production API or real business records during development until the owner approves the deployment and test workflow.


## Continuous integration

Flutter CI runs dependency resolution, Dart formatting, static analysis, widget tests, and an ephemeral Android debug APK build. The generated Android platform scaffold and APK are produced in the CI runner; they are not committed to this repository. A successful run publishes `red-bricks-debug-apk` as a 14-day GitHub Actions artifact.
