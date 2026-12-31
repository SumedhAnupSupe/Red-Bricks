from typing import Any

from pydantic import BaseModel, Field, field_validator


class CorrectionRequest(BaseModel):
    changes: dict[str, Any] = Field(min_length=1)
    reason: str = Field(min_length=3, max_length=1000)

    @field_validator("reason")
    @classmethod
    def clean_reason(cls, value: str) -> str:
        value = value.strip()
        if len(value) < 3:
            raise ValueError("A meaningful correction reason is required")
        return value
