from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.operations import ProductionBrickSize, WorkerPaymentType


class ProductionCreate(BaseModel):
    idempotency_key: UUID
    challan_number: str = Field(min_length=1, max_length=80)
    production_date: date
    worker_name: str = Field(min_length=1, max_length=120)
    brick_size: ProductionBrickSize
    quantity_bricks: int = Field(ge=0)
    cage_count: int = Field(ge=0)
    kiln_number: str = Field(min_length=1, max_length=100)
    photo_id: UUID | None = None

    @field_validator("challan_number", "worker_name", "kiln_number")
    @classmethod
    def clean_required_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Value cannot be blank")
        return value


class ProductionView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    idempotency_key: UUID
    challan_number: str
    production_date: date
    worker_name: str
    brick_size: ProductionBrickSize
    quantity_bricks: int
    cage_count: int
    kiln_number: str
    review_status: str
    review_note: str | None
    reviewed_by: UUID | None
    reviewed_at: datetime | None
    photo_id: UUID | None
    created_by: UUID
    created_at: datetime


class WorkerPaymentCreate(BaseModel):
    idempotency_key: UUID
    payment_date: date
    worker_name: str = Field(min_length=1, max_length=120)
    payment_type: WorkerPaymentType
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    payment_info: str | None = Field(default=None, max_length=500)

    @field_validator("worker_name")
    @classmethod
    def clean_worker_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Worker name cannot be blank")
        return value

    @field_validator("payment_info")
    @classmethod
    def clean_payment_info(cls, value: str | None) -> str | None:
        return value.strip() or None if value is not None else None


class WorkerPaymentView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    idempotency_key: UUID
    payment_date: date
    worker_name: str
    payment_type: WorkerPaymentType
    amount: Decimal
    payment_info: str | None
    created_by: UUID
    created_at: datetime
