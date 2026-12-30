from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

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
