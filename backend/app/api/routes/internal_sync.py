import hmac

from fastapi import APIRouter, Depends, Header, HTTPException
from google.auth.exceptions import GoogleAuthError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.session import get_db
from app.workers.sync_outbox import build_adapter, process_one

router = APIRouter(prefix="/internal/sync", tags=["internal synchronization"])


@router.post("/run")
def run_one_sync_job(
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
) -> dict:
    settings = get_settings()
    secret = settings.sync_worker_secret.get_secret_value() if settings.sync_worker_secret else None
    if not secret:
        raise HTTPException(status_code=503, detail="Sync worker is not configured")
    supplied = authorization.removeprefix("Bearer ").strip() if authorization else ""
    if not hmac.compare_digest(supplied, secret):
        raise HTTPException(status_code=401, detail="Invalid sync worker credentials")
    try:
        adapter = build_adapter()
    except (RuntimeError, ValueError, GoogleAuthError):
        raise HTTPException(status_code=503, detail="Google Sheets integration is not configured") from None
    return process_one(db, adapter)
