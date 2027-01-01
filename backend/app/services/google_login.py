"""Verify Google identity with Google's maintained library; never trust client claims."""
from fastapi import HTTPException
from google.auth.transport.requests import Request
from google.oauth2 import id_token

from app.core.config import get_settings


def verified_subject(token: str) -> str:
    audience = get_settings().google_login_client_id
    if not audience:
        raise HTTPException(503, "Google sign-in is not configured yet")
    try:
        claims = id_token.verify_oauth2_token(token, Request(), audience=audience)
    except ValueError:
        raise HTTPException(401, "Google identity could not be verified") from None
    except Exception:  # noqa: BLE001 - never expose provider exceptions containing tokens.
        raise HTTPException(503, "Google verification is temporarily unavailable") from None
    subject = claims.get("sub")
    if not isinstance(subject, str) or not subject or len(subject) > 255 or claims.get("email_verified") is not True:
        raise HTTPException(401, "Google identity could not be verified")
    return subject
