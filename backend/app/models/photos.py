from datetime import datetime, timezone
from uuid import UUID, uuid4

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class PhotoAsset(Base):
    __tablename__ = "photo_assets"
    __table_args__ = (
        CheckConstraint("file_size > 0 AND file_size <= 3000000", name="ck_photo_asset_size"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    idempotency_key: Mapped[UUID] = mapped_column(Uuid, nullable=False, unique=True, index=True)
    submission_type: Mapped[str] = mapped_column(String(16), nullable=False)
    drive_file_id: Mapped[str] = mapped_column(String(200), nullable=False, unique=True)
    mime_type: Mapped[str] = mapped_column(String(80), nullable=False)
    file_size: Mapped[int] = mapped_column(Integer, nullable=False)
    created_by: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )
