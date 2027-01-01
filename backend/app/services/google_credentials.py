"""Server-side Google credentials; never sent to the mobile client."""
import json
from pathlib import Path

from google.oauth2 import credentials, service_account


def load_credentials(raw_json: str, scopes: list[str]):
    info = json.loads(raw_json)
    if info.get("type") == "authorized_user":
        return credentials.Credentials.from_authorized_user_info(info, scopes=scopes)
    if info.get("type") == "service_account":
        return service_account.Credentials.from_service_account_info(info, scopes=scopes)
    raise ValueError("Unsupported Google credential type")


def configured_credentials_json(settings) -> str | None:
    cloud_json = getattr(settings, "google_oauth_credentials_json", None)
    if cloud_json:
        return cloud_json.get_secret_value()
    if settings.google_oauth_token_file:
        path = Path(settings.google_oauth_token_file).expanduser()
        if path.stat().st_mode & 0o077:
            raise ValueError("Google credential file must be private (chmod 600)")
        return path.read_text(encoding="utf-8")
    if settings.google_service_account_json:
        return settings.google_service_account_json.get_secret_value()
    return None
