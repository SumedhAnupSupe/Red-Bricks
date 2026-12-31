from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class PhotoAssetView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    idempotency_key: UUID
    submission_type: str
    drive_file_id: str
    mime_type: str
    file_size: int
    created_by: UUID
    created_at: datetime
