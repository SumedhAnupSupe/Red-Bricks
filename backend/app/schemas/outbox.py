from datetime import datetime
from uuid import UUID

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models.outbox import SyncStatus


class OutboxView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    submission_type: str
    submission_id: UUID
    idempotency_key: UUID
    status: SyncStatus
    attempt_count: int
    last_error: str | None
    spreadsheet_row: str | None
    created_at: datetime
    updated_at: datetime



class SyncJobResolution(BaseModel):
    action: Literal["mark_synced", "retry"]
    reason: str = Field(min_length=3, max_length=1000)
    spreadsheet_row: str | None = Field(default=None, max_length=100)
    verified_no_remote_row: bool = False

    @model_validator(mode="after")
    def validate_resolution(self):
        if len(self.reason.strip()) < 3:
            raise ValueError("A meaningful reconciliation reason is required")
        if self.action == "mark_synced" and not self.spreadsheet_row:
            raise ValueError("Spreadsheet row is required when marking a job synced")
        if self.action == "retry" and not self.verified_no_remote_row:
            raise ValueError("Confirm that no row exists before retrying")
        return self
