from datetime import UTC, date, datetime
from decimal import Decimal
from enum import StrEnum
from uuid import UUID, uuid4

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Numeric,
    String,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class BrickSize(StrEnum):
    FOUR_INCH = "4_inch"
    SIX_INCH = "6_inch"


class Customer(Base):
    __tablename__ = "customers"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    name: Mapped[str] = mapped_column(String(160), nullable=False, unique=True, index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(UTC), onupdate=lambda: datetime.now(UTC), nullable=False)

    rates: Mapped[list["CustomerRate"]] = relationship(back_populates="customer")


class CustomerRate(Base):
    __tablename__ = "customer_rates"
    __table_args__ = (
        UniqueConstraint("customer_id", "brick_size", "effective_from", name="uq_customer_rate_effective_date"),
        CheckConstraint("rate_per_1000 >= 0", name="ck_customer_rate_non_negative"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    customer_id: Mapped[UUID] = mapped_column(ForeignKey("customers.id", ondelete="RESTRICT"), nullable=False, index=True)
    brick_size: Mapped[BrickSize] = mapped_column(
        Enum(BrickSize, name="brick_size", native_enum=False, values_callable=lambda values: [item.value for item in values], length=16),
        nullable=False,
    )
    rate_per_1000: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    effective_from: Mapped[date] = mapped_column(Date, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False)

    customer: Mapped[Customer] = relationship(back_populates="rates")


class CustomerSite(Base):
    __tablename__ = "customer_sites"
    __table_args__ = (UniqueConstraint("customer_id", "name", name="uq_customer_site_name"),)
    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    customer_id: Mapped[UUID] = mapped_column(ForeignKey("customers.id", ondelete="RESTRICT"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(UTC), onupdate=lambda: datetime.now(UTC), nullable=False)


class SiteRate(Base):
    __tablename__ = "site_rates"
    __table_args__ = (
        UniqueConstraint("site_id", "brick_size", "effective_from", name="uq_site_rate_effective_date"),
        CheckConstraint("rate_per_1000 >= 0", name="ck_site_rate_non_negative"),
    )
    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    site_id: Mapped[UUID] = mapped_column(ForeignKey("customer_sites.id", ondelete="RESTRICT"), nullable=False, index=True)
    brick_size: Mapped[BrickSize] = mapped_column(Enum(BrickSize, name="site_brick_size", native_enum=False, values_callable=lambda values: [item.value for item in values], length=16), nullable=False)
    rate_per_1000: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    effective_from: Mapped[date] = mapped_column(Date, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False)
