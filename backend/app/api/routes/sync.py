from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import require_admin
from app.db.session import get_db
from app.models.identity import User
from app.models.outbox import SpreadsheetOutbox, SyncStatus
from app.models.review import AdminAuditLog
from app.schemas.outbox import OutboxView, SyncJobResolution

router = APIRouter(prefix="/admin/sync-jobs", tags=["spreadsheet synchronization"])


@router.get("", response_model=list[OutboxView])
def list_sync_jobs(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> list[OutboxView]:
    return (
        db.query(SpreadsheetOutbox)
        .order_by(SpreadsheetOutbox.created_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )


@router.post("/{job_id}/retry", response_model=OutboxView)
def retry_sync_job(
    job_id: UUID,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> OutboxView:
    job = db.query(SpreadsheetOutbox).filter(SpreadsheetOutbox.id == job_id).one_or_none()
    if job is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sync job not found")
    if job.status != SyncStatus.FAILED:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Only failed sync jobs can be queued for retry",
        )
    job.status = SyncStatus.PENDING
    job.last_error = None
    db.commit()
    db.refresh(job)
    return job



@router.post("/{job_id}/resolve", response_model=OutboxView)
def resolve_sync_job(
    job_id: UUID,
    payload: SyncJobResolution,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> OutboxView:
    job = (
        db.query(SpreadsheetOutbox)
        .filter(SpreadsheetOutbox.id == job_id)
        .with_for_update()
        .one_or_none()
    )
    if job is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sync job not found")
    if job.status != SyncStatus.MANUAL_REVIEW:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Only jobs requiring manual review can be resolved",
        )

    before = {
        "status": job.status.value,
        "spreadsheet_row": job.spreadsheet_row,
        "last_error": job.last_error,
        "attempt_count": job.attempt_count,
    }
    if payload.action == "mark_synced":
        job.status = SyncStatus.SYNCED
        job.spreadsheet_row = payload.spreadsheet_row
        action = "sync_marked_synced"
    else:
        # Admin explicitly confirms the remote row was checked and does not exist.
        job.status = SyncStatus.PENDING
        job.spreadsheet_row = None
        action = "sync_retry_authorized"
    job.last_error = None
    job.updated_at = datetime.now(timezone.utc)
    after = {
        "status": job.status.value,
        "spreadsheet_row": job.spreadsheet_row,
        "last_error": job.last_error,
        "attempt_count": job.attempt_count,
    }
    db.add(
        AdminAuditLog(
            actor_id=admin.id,
            submission_type="sync_job",
            submission_id=job.id,
            action=action,
            reason=payload.reason.strip(),
            before_state=before,
            after_state=after,
        )
    )
    db.commit()
    db.refresh(job)
    return job
