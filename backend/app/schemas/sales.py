from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class SaleCreate(BaseModel):
    idempotency_key: UUID
    challan_number: str = Field(min_length=1, max_length=80)
    sale_date: date
    vehicle_number: str = Field(min_length=1, max_length=40)
    customer_id: UUID
    quantity_4_inch: int = Field(default=0, ge=0)
    kiln_4_inch: str | None = Field(default=None, max_length=100)
    quantity_6_inch: int = Field(default=0, ge=0)
    kiln_6_inch: str | None = Field(default=None, max_length=100)

    @field_validator("challan_number", "vehicle_number")
    @classmethod
    def clean_required_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Value cannot be blank")
        return value

    @field_validator("kiln_4_inch", "kiln_6_inch")
    @classmethod
    def clean_kiln(cls, value: str | None) -> str | None:
        return value.strip() if value and value.strip() else None

    @model_validator(mode="after")
    def validate_quantities_and_kilns(self):
        if self.quantity_4_inch == 0 and self.quantity_6_inch == 0:
            raise ValueError("At least one brick quantity must be greater than zero")
        if self.quantity_4_inch > 0 and not self.kiln_4_inch:
            raise ValueError("4-inch kiln is required when 4-inch quantity is entered")
        if self.quantity_6_inch > 0 and not self.kiln_6_inch:
            raise ValueError("6-inch kiln is required when 6-inch quantity is entered")
        if self.quantity_4_inch == 0 and self.kiln_4_inch:
            raise ValueError("4-inch kiln must be empty when 4-inch quantity is zero")
        if self.quantity_6_inch == 0 and self.kiln_6_inch:
            raise ValueError("6-inch kiln must be empty when 6-inch quantity is zero")
        return self


class SaleView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    idempotency_key: UUID
    challan_number: str
    sale_date: date
    vehicle_number: str
    customer_id: UUID
    quantity_4_inch: int
    kiln_4_inch: str | None
    quantity_6_inch: int
    kiln_6_inch: str | None
    rate_4_inch_snapshot: Decimal | None
    rate_6_inch_snapshot: Decimal | None
    created_by: UUID
    created_at: datetime
