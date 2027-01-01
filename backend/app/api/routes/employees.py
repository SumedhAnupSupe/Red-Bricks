from datetime import UTC, datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.api.deps import require_admin
from app.core.security import hash_password
from app.db.session import get_db
from app.models.identity import EmployeePermission, User
from app.schemas.auth import (
    CreateEmployeeRequest,
    ResetPasswordRequest,
    UpdateEmployeeRequest,
    UserView,
)

router = APIRouter(prefix="/admin/employees", tags=["employee administration"])


def view(user: User) -> UserView:
    return UserView(
        id=user.id,
        username=user.username,
        display_name=user.display_name,
        is_admin=user.is_admin,
        is_active=user.is_active,
        permissions=[item.permission for item in user.permissions],
    )


@router.get("", response_model=list[UserView])
def list_employees(_: User = Depends(require_admin), db: Session = Depends(get_db)) -> list[UserView]:
    users = db.query(User).options(selectinload(User.permissions)).order_by(User.created_at.desc()).all()
    return [view(user) for user in users]


@router.post("", response_model=UserView, status_code=status.HTTP_201_CREATED)
def create_employee(
    payload: CreateEmployeeRequest,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> UserView:
    user = User(
        username=payload.username,
        display_name=payload.display_name.strip(),
        password_hash=hash_password(payload.temporary_password),
        is_admin=False,
        is_active=True,
        permissions=[EmployeePermission(permission=p) for p in set(payload.permissions)],
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Username already exists") from None
    db.refresh(user)
    return view(user)


@router.patch("/{user_id}", response_model=UserView)
def update_employee(
    user_id: UUID,
    payload: UpdateEmployeeRequest,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> UserView:
    user = (
        db.query(User)
        .options(selectinload(User.permissions), selectinload(User.refresh_tokens))
        .filter(User.id == user_id, User.is_admin.is_(False))
        .one_or_none()
    )
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Employee not found")

    changes = payload.model_dump(exclude_unset=True)
    if changes.get("display_name") is not None:
        user.display_name = changes["display_name"].strip()
    if changes.get("is_active") is False:
        user.is_active = False
        now = datetime.now(UTC)
        for token in user.refresh_tokens:
            if token.revoked_at is None:
                token.revoked_at = now
    elif changes.get("is_active") is True:
        user.is_active = True
    if changes.get("permissions") is not None:
        requested = set(changes["permissions"])
        existing = {item.permission for item in user.permissions}
        # Keep retained rows: replacing them can INSERT before DELETE and violate
        # the unique (user_id, permission) constraint during the same flush.
        user.permissions[:] = [
            item for item in user.permissions if item.permission in requested
        ]
        user.permissions.extend(
            EmployeePermission(permission=p) for p in requested - existing
        )

    db.commit()
    db.refresh(user)
    return view(user)


@router.post("/{user_id}/reset-password", status_code=status.HTTP_204_NO_CONTENT)
def reset_employee_password(
    user_id: UUID,
    payload: ResetPasswordRequest,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> None:
    user = (
        db.query(User)
        .options(selectinload(User.refresh_tokens))
        .filter(User.id == user_id, User.is_admin.is_(False))
        .one_or_none()
    )
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Employee not found")

    user.password_hash = hash_password(payload.temporary_password)
    user.token_version += 1
    now = datetime.now(UTC)
    for token in user.refresh_tokens:
        if token.revoked_at is None:
            token.revoked_at = now
    db.commit()
