"""Run locally with a Desktop OAuth client JSON; never paste credentials into chat."""
import argparse
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

SCOPES = ["https://www.googleapis.com/auth/spreadsheets", "https://www.googleapis.com/auth/drive.file"]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--client", required=True, type=Path, help="Local Desktop OAuth client JSON")
    args = parser.parse_args()
    from google_auth_oauthlib.flow import InstalledAppFlow

    backend = Path(__file__).resolve().parents[1]
    secret_dir = backend / ".secrets"
    secret_dir.mkdir(mode=0o700, exist_ok=True)
    secret_dir.chmod(0o700)
    destination = secret_dir / "authorized-user.json"
    if destination.exists():
        print("Authorization already exists. Move it privately before reauthorizing.")
        return 1
    info = json.loads(args.client.expanduser().read_text())
    if "installed" not in info:
        print("Use a Desktop app OAuth client JSON.")
        return 1
    flow = InstalledAppFlow.from_client_config(info, SCOPES)
    credentials = flow.run_local_server(
        host="127.0.0.1", port=0, open_browser=True,
        authorization_prompt_message="Complete Google authorization in the browser window.",
        success_message="Red Bricks authorization received. You can close this tab.",
        timeout_seconds=300, prompt="consent",
    )
    if not credentials.refresh_token:
        print("No offline authorization received. Setup was not saved.")
        return 1
    fd = os.open(destination, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w") as output:
        info = json.loads(credentials.to_json())
        info["type"] = "authorized_user"
        output.write(json.dumps(info))
    print(f"Authorization saved privately: {destination}")
    print("Next: verify the response Sheet, create the private photo folder, and enable backend configuration.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception:  # noqa: BLE001 - never print credential-bearing OAuth errors.
        # OAuth exceptions may contain authorization codes or token responses.
        print("Google authorization did not complete. Check the selected project, APIs and consent settings; no credentials are printed.", file=sys.stderr)
        raise SystemExit(1) from None
