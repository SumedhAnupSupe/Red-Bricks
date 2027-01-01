from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.api.deps import get_current_user
from app.core.config import get_settings
from app.core.security import (
    create_access_token,
    create_refresh_token,
    hash_refresh_token,
    verify_password,
)
from app.db.session import get_db
from app.models.identity import RefreshToken, User
from app.schemas.auth import (
    GoogleLinkRequest,
    GoogleLoginRequest,
    LoginRequest,
    RefreshRequest,
    TokenPair,
    UserView,
)
from app.services.google_login import verified_subject

router = APIRouter(prefix="/auth", tags=["authentication"])


def issue_tokens(db: Session, user: User, session_expires_at: datetime | None = None) -> TokenPair:
    settings = get_settings()
    session_expires_at = session_expires_at or datetime.now(UTC) + timedelta(days=settings.refresh_token_days)
    access, expires_in = create_access_token(user.id, user.token_version, session_expires_at=session_expires_at)
    refresh, digest = create_refresh_token()
    db.add(
        RefreshToken(
            user_id=user.id,
            token_hash=digest,
            expires_at=session_expires_at,
        )
    )
    db.commit()
    return TokenPair(access_token=access, refresh_token=refresh, expires_in=expires_in)


def user_view(user: User) -> UserView:
    return UserView(
        id=user.id,
        username=user.username,
        display_name=user.display_name,
        is_admin=user.is_admin,
        is_active=user.is_active,
        permissions=[item.permission for item in user.permissions],
    )


@router.post("/login", response_model=TokenPair)
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> TokenPair:
    user = (
        db.query(User)
        .options(selectinload(User.permissions))
        .filter(User.username == payload.username)
        .one_or_none()
    )
    if user is None or not user.is_active or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    return issue_tokens(db, user)


@router.post("/refresh", response_model=TokenPair)
def refresh(payload: RefreshRequest, db: Session = Depends(get_db)) -> TokenPair:
    token = (
        db.query(RefreshToken)
        .filter(RefreshToken.token_hash == hash_refresh_token(payload.refresh_token))
        .one_or_none()
    )
    now = datetime.now(UTC)
    if token is None or token.revoked_at is not None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token unavailable")
    expires_at = token.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=UTC)
    if expires_at <= now:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token unavailable")

    # Atomic compare-and-set: only one concurrent request can rotate a given token.
    result = db.execute(
        update(RefreshToken)
        .where(
            RefreshToken.id == token.id,
            RefreshToken.revoked_at.is_(None),
            RefreshToken.expires_at > now,
        )
        .values(revoked_at=now)
        .execution_options(synchronize_session=False)
    )
    if result.rowcount != 1:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token unavailable")

    user = (
        db.query(User)
        .options(selectinload(User.permissions))
        .filter(User.id == token.user_id, User.is_active.is_(True))
        .one_or_none()
    )
    if user is None:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token unavailable")
    return issue_tokens(db, user, session_expires_at=expires_at)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(payload: RefreshRequest, db: Session = Depends(get_db)) -> None:
    token = (
        db.query(RefreshToken)
        .filter(RefreshToken.token_hash == hash_refresh_token(payload.refresh_token))
        .one_or_none()
    )
    if token is not None and token.revoked_at is None:
        token.revoked_at = datetime.now(UTC)
        db.commit()


@router.get("/me", response_model=UserView)
def me(user: User = Depends(get_current_user)) -> UserView:
    return user_view(user)


@router.get("/google/config")
def google_config():
    client_id = get_settings().google_login_client_id
    return {"enabled": bool(client_id), "client_id": client_id}


@router.post("/google", response_model=TokenPair)
def google_login(payload: GoogleLoginRequest, db: Session = Depends(get_db)):
    subject = verified_subject(payload.id_token)
    user = db.query(User).filter(User.google_subject == subject, User.is_active.is_(True)).one_or_none()
    if user is None:
        raise HTTPException(403, "Sign in with your employee password first, then link this Google account. Inactive accounts cannot sign in.")
    return issue_tokens(db, user)


@router.post("/google/link", status_code=204)
def link_google(payload: GoogleLinkRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not verify_password(payload.password, user.password_hash):
        raise HTTPException(401, "Incorrect employee password")
    subject = verified_subject(payload.id_token)
    if user.google_subject and user.google_subject != subject:
        raise HTTPException(409, "A different Google account is already linked")
    user.google_subject = subject
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Google account is already linked to another employee") from None
