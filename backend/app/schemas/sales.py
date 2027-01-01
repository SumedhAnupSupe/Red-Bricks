from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.models.customer import BrickSize


class SaleCreate(BaseModel):
    idempotency_key: UUID
    challan_number: str = Field(min_length=1, max_length=80)
    sale_date: date
    vehicle_number: str = Field(min_length=1, max_length=40)
    customer_id: UUID
    site_id: UUID | None = None
    brick_size: BrickSize
    has_additional_4_inch: bool | None = None
    quantity_4_inch: int = Field(default=0, ge=0)
    kiln_4_inch: str | None = Field(default=None, max_length=100)
    quantity_6_inch: int = Field(default=0, ge=0)
    kiln_6_inch: str | None = Field(default=None, max_length=100)
    photo_id: UUID | None = None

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
        if self.brick_size == BrickSize.FOUR_INCH:
            if self.quantity_4_inch <= 0 or self.quantity_6_inch != 0:
                raise ValueError("A 4-inch sale requires only a positive 4-inch quantity")
            if self.has_additional_4_inch is not None:
                raise ValueError("Additional 4-inch flag is only used for a 6-inch primary sale")
        else:
            if self.quantity_6_inch <= 0 or self.has_additional_4_inch is None:
                raise ValueError("A 6-inch sale requires a 6-inch quantity and the additional 4-inch choice")
            if self.has_additional_4_inch and self.quantity_4_inch <= 0:
                raise ValueError("4-inch quantity is required when additional 4-inch bricks are selected")
            if not self.has_additional_4_inch and self.quantity_4_inch != 0:
                raise ValueError("4-inch quantity must be zero when additional 4-inch bricks are not selected")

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
    site_id: UUID | None = None
    brick_size: BrickSize
    has_additional_4_inch: bool | None
    quantity_4_inch: int
    kiln_4_inch: str | None
    quantity_6_inch: int
    kiln_6_inch: str | None
    site_name_snapshot: str | None = None
    rate_4_inch_snapshot: Decimal | None
    rate_6_inch_snapshot: Decimal | None
    review_status: str
    review_note: str | None
    reviewed_by: UUID | None
    reviewed_at: datetime | None
    photo_id: UUID | None
    created_by: UUID
    created_at: datetime
