from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.customer import BrickSize


class CustomerCreate(BaseModel):
    name: str = Field(min_length=1, max_length=160)

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Customer name cannot be blank")
        return value


class CustomerUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=160)
    is_active: bool | None = None

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        if not value:
            raise ValueError("Customer name cannot be blank")
        return value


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


class SiteView(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    customer_id: UUID
    name: str
    is_active: bool
    created_at: datetime
    updated_at: datetime


class SiteRateView(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    site_id: UUID
    brick_size: BrickSize
    rate_per_1000: Decimal
    effective_from: date
    created_at: datetime
