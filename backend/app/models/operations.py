from datetime import UTC, date, datetime
from decimal import Decimal
from enum import StrEnum
from uuid import UUID, uuid4

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class ProductionBrickSize(StrEnum):
    FOUR_INCH = "4_inch"
    SIX_INCH = "6_inch"


class WorkerPaymentType(StrEnum):
    ADVANCE = "advance"
    WEEKLY_SALARY = "weekly_salary"


class ProductionRecord(Base):
    __tablename__ = "production_records"
    __table_args__ = (
        CheckConstraint("quantity_bricks >= 0", name="ck_production_quantity_non_negative"),
        CheckConstraint("cage_count >= 0", name="ck_production_cage_count_non_negative"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    idempotency_key: Mapped[UUID] = mapped_column(Uuid, nullable=False, unique=True, index=True)
    challan_number: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    production_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    worker_name: Mapped[str] = mapped_column(String(120), nullable=False)
    brick_size: Mapped[ProductionBrickSize] = mapped_column(
        Enum(ProductionBrickSize, name="production_brick_size", native_enum=False, values_callable=lambda values: [item.value for item in values], length=16),
        nullable=False,
    )
    quantity_bricks: Mapped[int] = mapped_column(Integer, nullable=False)
    cage_count: Mapped[int] = mapped_column(Integer, nullable=False)
    kiln_number: Mapped[str] = mapped_column(String(100), nullable=False)
    review_status: Mapped[str] = mapped_column(String(16), nullable=False, default="pending")
    review_note: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    reviewed_by: Mapped[UUID | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    photo_id: Mapped[UUID | None] = mapped_column(ForeignKey("photo_assets.id", ondelete="RESTRICT"), nullable=True)
    created_by: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False)


class WorkerPaymentRecord(Base):
    __tablename__ = "worker_payment_records"
    __table_args__ = (CheckConstraint("amount > 0", name="ck_worker_payment_amount_positive"),)

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    idempotency_key: Mapped[UUID] = mapped_column(Uuid, nullable=False, unique=True, index=True)
    payment_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    worker_name: Mapped[str] = mapped_column(String(120), nullable=False)
    payment_type: Mapped[WorkerPaymentType] = mapped_column(
        Enum(WorkerPaymentType, name="worker_payment_type", native_enum=False, values_callable=lambda values: [item.value for item in values], length=24),
        nullable=False,
    )
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    payment_info: Mapped[str | None] = mapped_column(String(500), nullable=True)
    created_by: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False)
