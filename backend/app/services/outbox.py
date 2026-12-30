from uuid import UUID

from sqlalchemy.orm import Session

from app.models.outbox import SpreadsheetOutbox


def enqueue_sync_job(
    db: Session,
    *,
    submission_type: str,
    submission_id: UUID,
    idempotency_key: UUID,
) -> None:
    db.add(
        SpreadsheetOutbox(
            submission_type=submission_type,
            submission_id=submission_id,
            idempotency_key=idempotency_key,
        )
    )
