from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.models.customer import BrickSize


class CustomerCreate(BaseModel):
    name: str = Field(min_length=1, max_length=160)


class CustomerUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=160)
    is_active: bool | None = None


class CustomerView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    is_active: bool
    created_at: datetime
    updated_at: datetime


class CustomerRateCreate(BaseModel):
    brick_size: BrickSize
    rate_per_1000: Decimal = Field(ge=0, max_digits=12, decimal_places=2)
    effective_from: date


class CustomerRateView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    customer_id: UUID
    brick_size: BrickSize
    rate_per_1000: Decimal
    effective_from: date
    created_at: datetime
