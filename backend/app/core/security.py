import hashlib
import secrets
from datetime import UTC, datetime, timedelta
from uuid import UUID

import jwt
from pwdlib import PasswordHash

from app.core.config import get_settings

_password_hash = PasswordHash.recommended()


def hash_password(password: str) -> str:
    return _password_hash.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return _password_hash.verify(password, password_hash)
    except Exception:  # noqa: BLE001 - malformed stored hashes must fail closed during login.
        return False


def create_access_token(user_id: UUID, token_version: int = 0, *, session_expires_at: datetime | None = None) -> tuple[str, int]:
    settings = get_settings()
    expires = timedelta(minutes=settings.access_token_minutes)
    now = datetime.now(UTC)
    deadline = min(now + expires, session_expires_at) if session_expires_at else now + expires
    token = jwt.encode({"sub": str(user_id), "iss": settings.jwt_issuer, "iat": now, "exp": deadline, "type": "access", "ver": token_version}, settings.jwt_secret.get_secret_value(), algorithm="HS256")
    return token, max(0, int((deadline - now).total_seconds()))


def decode_access_token(token: str) -> tuple[UUID, int]:
    settings = get_settings()
    payload = jwt.decode(token, settings.jwt_secret.get_secret_value(), algorithms=["HS256"], issuer=settings.jwt_issuer, options={"require": ["sub", "exp", "iat", "iss", "type", "ver"]})
    if payload.get("type") != "access":
        raise jwt.InvalidTokenError("Wrong token type")
    return UUID(payload["sub"]), int(payload["ver"])


def create_refresh_token() -> tuple[str, str]:
    raw = secrets.token_urlsafe(48)
    return raw, hashlib.sha256(raw.encode("utf-8")).hexdigest()


def hash_refresh_token(raw: str) -> str:
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()
