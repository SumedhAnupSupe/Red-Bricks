from datetime import UTC, date, datetime
from decimal import Decimal
from uuid import UUID, uuid4

from sqlalchemy import Boolean, Date, DateTime, Enum, ForeignKey, Integer, Numeric, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.customer import BrickSize


class SaleRecord(Base):
    __tablename__ = "sale_records"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    idempotency_key: Mapped[UUID] = mapped_column(Uuid, nullable=False, unique=True, index=True)
    challan_number: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    sale_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    vehicle_number: Mapped[str] = mapped_column(String(40), nullable=False)
    brick_size: Mapped[BrickSize] = mapped_column(
        Enum(BrickSize, name="sale_brick_size", native_enum=False, values_callable=lambda values: [item.value for item in values], length=16),
        nullable=False,
    )
    has_additional_4_inch: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    customer_id: Mapped[UUID] = mapped_column(ForeignKey("customers.id", ondelete="RESTRICT"), nullable=False, index=True)
    site_id: Mapped[UUID | None] = mapped_column(ForeignKey("customer_sites.id", ondelete="RESTRICT"), nullable=True, index=True)
    site_name_snapshot: Mapped[str | None] = mapped_column(String(160), nullable=True)
    quantity_4_inch: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    kiln_4_inch: Mapped[str | None] = mapped_column(String(100), nullable=True)
    quantity_6_inch: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    kiln_6_inch: Mapped[str | None] = mapped_column(String(100), nullable=True)
    rate_4_inch_snapshot: Mapped[Decimal | None] = mapped_column(Numeric(12, 2), nullable=True)
    rate_6_inch_snapshot: Mapped[Decimal | None] = mapped_column(Numeric(12, 2), nullable=True)
    review_status: Mapped[str] = mapped_column(String(16), nullable=False, default="pending")
    review_note: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    reviewed_by: Mapped[UUID | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    photo_id: Mapped[UUID | None] = mapped_column(ForeignKey("photo_assets.id", ondelete="RESTRICT"), nullable=True)
    created_by: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False)

    customer = relationship("Customer")
    creator = relationship("User", foreign_keys=[created_by])
