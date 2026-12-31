from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import require_admin
from app.db.session import get_db
from app.models.identity import User
from app.models.operations import ProductionRecord, WorkerPaymentRecord
from app.models.review import AdminAuditLog
from app.models.sales import SaleRecord
from app.schemas.review import AuditLogView, ReviewDecision

router = APIRouter(prefix="/admin", tags=["admin review"])

_RECORDS = {
    "sales": SaleRecord,
    "production": ProductionRecord,
    "worker_payment": WorkerPaymentRecord,
}


def _snapshot(record) -> dict:
    return {
        "id": str(record.id),
        "review_status": record.review_status,
        "review_note": record.review_note,
        "reviewed_by": str(record.reviewed_by) if record.reviewed_by else None,
        "reviewed_at": record.reviewed_at.isoformat() if record.reviewed_at else None,
    }


@router.patch("/reviews/{submission_type}/{submission_id}")
def decide_review(
    submission_type: str,
    submission_id: UUID,
    payload: ReviewDecision,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    model = _RECORDS.get(submission_type)
    if model is None:
        raise HTTPException(status_code=404, detail="Submission type not found")
    record = db.query(model).filter(model.id == submission_id).with_for_update().one_or_none()
    if record is None:
        raise HTTPException(status_code=404, detail="Submission not found")

    before = _snapshot(record)
    record.review_status = payload.status.value
    record.review_note = payload.reason
    record.reviewed_by = admin.id
    record.reviewed_at = datetime.now(timezone.utc)
    after = _snapshot(record)
    db.add(
        AdminAuditLog(
            actor_id=admin.id,
            submission_type=submission_type,
            submission_id=record.id,
            action=f"review_{payload.status.value}",
            reason=payload.reason,
            before_state=before,
            after_state=after,
        )
    )
    db.commit()
    return {"submission_type": submission_type, "submission_id": str(record.id), **after}


@router.get("/reviews/{submission_type}/{submission_id}/history", response_model=list[AuditLogView])
def review_history(
    submission_type: str,
    submission_id: UUID,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> list[AuditLogView]:
    if submission_type not in _RECORDS:
        raise HTTPException(status_code=404, detail="Submission type not found")
    return (
        db.query(AdminAuditLog)
        .filter(
            AdminAuditLog.submission_type == submission_type,
            AdminAuditLog.submission_id == submission_id,
        )
        .order_by(AdminAuditLog.created_at.asc(), AdminAuditLog.id.asc())
        .all()
    )
