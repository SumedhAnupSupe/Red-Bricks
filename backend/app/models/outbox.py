from datetime import UTC, datetime
from enum import StrEnum
from uuid import UUID, uuid4

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Enum,
    Index,
    Integer,
    String,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class SyncStatus(StrEnum):
    PENDING = "pending"
    PROCESSING = "processing"
    SYNCED = "synced"
    FAILED = "failed"
    MANUAL_REVIEW = "manual_review"


class SpreadsheetOutbox(Base):
    __tablename__ = "spreadsheet_outbox"
    __table_args__ = (
        Index("ix_spreadsheet_outbox_status", "status", "created_at"),
        UniqueConstraint("submission_type", "submission_id", name="uq_outbox_submission"),
        CheckConstraint("attempt_count >= 0", name="ck_outbox_attempt_count_non_negative"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    submission_type: Mapped[str] = mapped_column(String(32), nullable=False)
    submission_id: Mapped[UUID] = mapped_column(Uuid, nullable=False)
    idempotency_key: Mapped[UUID] = mapped_column(Uuid, nullable=False, unique=True, index=True)
    status: Mapped[SyncStatus] = mapped_column(
        Enum(SyncStatus, name="spreadsheet_sync_status", native_enum=False, values_callable=lambda values: [item.value for item in values], length=16),
        nullable=False,
        default=SyncStatus.PENDING,
    )
    attempt_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    last_error: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    spreadsheet_row: Mapped[str | None] = mapped_column(String(100), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(UTC), onupdate=lambda: datetime.now(UTC), nullable=False)
