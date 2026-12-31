from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.api.deps import require_admin
from app.db.session import get_db
from app.models.customer import BrickSize, Customer
from app.models.identity import User
from app.models.operations import ProductionRecord, WorkerPaymentRecord
from app.models.outbox import SpreadsheetOutbox, SyncStatus
from app.models.review import AdminAuditLog
from app.models.sales import SaleRecord
from app.schemas.operations import ProductionCreate, WorkerPaymentCreate
from app.schemas.corrections import CorrectionRequest
from app.schemas.sales import SaleCreate
from app.services.rates import applicable_rate

router = APIRouter(prefix="/admin", tags=["admin corrections"])

_MODELS = {
    "sales": SaleRecord,
    "production": ProductionRecord,
    "worker_payment": WorkerPaymentRecord,
}
_ALLOWED = {
    "sales": {
        "challan_number", "sale_date", "vehicle_number", "customer_id", "brick_size",
        "has_additional_4_inch", "quantity_4_inch", "kiln_4_inch", "quantity_6_inch", "kiln_6_inch",
    },
    "production": {
        "challan_number", "production_date", "worker_name", "brick_size",
        "quantity_bricks", "cage_count", "kiln_number",
    },
    "worker_payment": {"payment_date", "worker_name", "payment_type", "amount", "payment_info"},
}


def _snapshot(record: Any) -> dict[str, Any]:
    result = {}
    for column in record.__table__.columns:
        value = getattr(record, column.name)
        if isinstance(value, datetime):
            result[column.name] = value.isoformat()
        elif isinstance(value, date):
            result[column.name] = value.isoformat()
        elif isinstance(value, Decimal):
            result[column.name] = str(value)
        elif isinstance(value, UUID):
            result[column.name] = str(value)
        elif hasattr(value, "value"):
            result[column.name] = value.value
        else:
            result[column.name] = value
    return result


def _validated_payload(submission_type: str, record: Any, changes: dict[str, Any]):
    if submission_type == "sales":
        current = {
            "idempotency_key": record.idempotency_key,
            "challan_number": record.challan_number,
            "sale_date": record.sale_date,
            "vehicle_number": record.vehicle_number,
            "customer_id": record.customer_id,
            "brick_size": record.brick_size,
            "has_additional_4_inch": record.has_additional_4_inch,
            "quantity_4_inch": record.quantity_4_inch,
            "kiln_4_inch": record.kiln_4_inch,
            "quantity_6_inch": record.quantity_6_inch,
            "kiln_6_inch": record.kiln_6_inch,
        }
        return SaleCreate.model_validate({**current, **changes})
    if submission_type == "production":
        current = {
            "idempotency_key": record.idempotency_key,
            "challan_number": record.challan_number,
            "production_date": record.production_date,
            "worker_name": record.worker_name,
            "brick_size": record.brick_size,
            "quantity_bricks": record.quantity_bricks,
            "cage_count": record.cage_count,
            "kiln_number": record.kiln_number,
        }
        return ProductionCreate.model_validate({**current, **changes})
    current = {
        "idempotency_key": record.idempotency_key,
        "payment_date": record.payment_date,
        "worker_name": record.worker_name,
        "payment_type": record.payment_type,
        "amount": record.amount,
        "payment_info": record.payment_info,
    }
    return WorkerPaymentCreate.model_validate({**current, **changes})


@router.patch("/corrections/{submission_type}/{submission_id}")
def correct_submission(
    submission_type: str,
    submission_id: UUID,
    payload: CorrectionRequest,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    model = _MODELS.get(submission_type)
    if model is None:
        raise HTTPException(status_code=404, detail="Submission type not found")
    unknown = set(payload.changes) - _ALLOWED[submission_type]
    if unknown:
        raise HTTPException(
            status_code=422,
            detail=f"Fields cannot be corrected: {', '.join(sorted(unknown))}",
        )
    record = db.query(model).filter(model.id == submission_id).with_for_update().one_or_none()
    if record is None:
        raise HTTPException(status_code=404, detail="Submission not found")

    try:
        validated = _validated_payload(submission_type, record, payload.changes)
    except ValidationError as error:
        raise HTTPException(status_code=422, detail=error.errors(include_url=False)) from None

    before = _snapshot(record)
    if submission_type == "sales":
        customer = db.query(Customer).filter(Customer.id == validated.customer_id).one_or_none()
        if customer is None:
            raise HTTPException(status_code=422, detail="Customer does not exist")
        rate_4 = applicable_rate(db, customer.id, BrickSize.FOUR_INCH, validated.sale_date) if validated.quantity_4_inch else None
        rate_6 = applicable_rate(db, customer.id, BrickSize.SIX_INCH, validated.sale_date) if validated.quantity_6_inch else None
        if validated.quantity_4_inch and rate_4 is None:
            raise HTTPException(status_code=409, detail="No effective 4-inch rate exists for the corrected sale date")
        if validated.quantity_6_inch and rate_6 is None:
            raise HTTPException(status_code=409, detail="No effective 6-inch rate exists for the corrected sale date")
        for field in (
            "challan_number", "sale_date", "vehicle_number", "customer_id", "brick_size",
            "has_additional_4_inch", "quantity_4_inch", "kiln_4_inch", "quantity_6_inch", "kiln_6_inch",
        ):
            setattr(record, field, getattr(validated, field))
        record.rate_4_inch_snapshot = rate_4.rate_per_1000 if rate_4 else None
        record.rate_6_inch_snapshot = rate_6.rate_per_1000 if rate_6 else None
    elif submission_type == "production":
        for field in _ALLOWED[submission_type]:
            setattr(record, field, getattr(validated, field))
    else:
        for field in _ALLOWED[submission_type]:
            setattr(record, field, getattr(validated, field))

    # Any business correction invalidates the previous review decision.
    record.review_status = "pending"
    record.review_note = None
    record.reviewed_by = None
    record.reviewed_at = None
    after = _snapshot(record)

    db.add(
        AdminAuditLog(
            actor_id=admin.id,
            submission_type=submission_type,
            submission_id=record.id,
            action="correct",
            reason=payload.reason,
            before_state=before,
            after_state=after,
        )
    )
    outbox = (
        db.query(SpreadsheetOutbox)
        .filter(
            SpreadsheetOutbox.submission_type == submission_type,
            SpreadsheetOutbox.submission_id == record.id,
        )
        .one_or_none()
    )
    if outbox is None:
        outbox = SpreadsheetOutbox(
            submission_type=submission_type,
            submission_id=record.id,
            idempotency_key=record.idempotency_key,
        )
        db.add(outbox)
    else:
        outbox.status = SyncStatus.PENDING
        outbox.last_error = None
        outbox.updated_at = datetime.now(timezone.utc)

    db.commit()
    return {"submission_type": submission_type, "submission_id": str(record.id), "record": after}


