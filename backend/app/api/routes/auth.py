from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, selectinload

from app.api.deps import get_current_user
from app.core.config import get_settings
from app.core.security import create_access_token, create_refresh_token, hash_refresh_token, verify_password
from app.db.session import get_db
from app.models.identity import RefreshToken, User
from app.schemas.auth import LoginRequest, RefreshRequest, TokenPair, UserView

router = APIRouter(prefix="/auth", tags=["authentication"])


def utc_datetime(value: datetime) -> datetime:
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


def issue_tokens(db: Session, user: User) -> TokenPair:
    settings = get_settings()
    access, expires_in = create_access_token(user.id, user.token_version)
    refresh, digest = create_refresh_token()
    db.add(RefreshToken(user_id=user.id, token_hash=digest, expires_at=datetime.now(timezone.utc) + timedelta(days=settings.refresh_token_days)))
    db.commit()
    return TokenPair(access_token=access, refresh_token=refresh, expires_in=expires_in)


def user_view(user: User) -> UserView:
    return UserView(id=user.id, username=user.username, display_name=user.display_name, is_admin=user.is_admin, is_active=user.is_active, permissions=[item.permission for item in user.permissions])


@router.post("/login", response_model=TokenPair)
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> TokenPair:
    user = db.query(User).options(selectinload(User.permissions)).filter(User.username == payload.username).one_or_none()
    if user is None or not user.is_active or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    return issue_tokens(db, user)


@router.post("/refresh", response_model=TokenPair)
def refresh(payload: RefreshRequest, db: Session = Depends(get_db)) -> TokenPair:
    token = db.query(RefreshToken).filter(RefreshToken.token_hash == hash_refresh_token(payload.refresh_token)).one_or_none()
    now = datetime.now(timezone.utc)
    if token is None or token.revoked_at is not None or utc_datetime(token.expires_at) <= now or not token.user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token unavailable")
    token.revoked_at = now
    db.flush()
    return issue_tokens(db, token.user)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(payload: RefreshRequest, db: Session = Depends(get_db)) -> None:
    token = db.query(RefreshToken).filter(RefreshToken.token_hash == hash_refresh_token(payload.refresh_token)).one_or_none()
    if token is not None and token.revoked_at is None:
        token.revoked_at = datetime.now(timezone.utc)
        db.commit()


@router.get("/me", response_model=UserView)
def me(user: User = Depends(get_current_user)) -> UserView:
    return user_view(user)
