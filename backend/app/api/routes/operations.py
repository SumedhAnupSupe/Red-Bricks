from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import require_admin, require_permission
from app.core.config import get_settings
from app.db.session import get_db
from app.models.identity import FormPermission, User
from app.models.operations import ProductionRecord, WorkerPaymentRecord
from app.models.photos import PhotoAsset
from app.schemas.operations import (
    ProductionCreate,
    ProductionView,
    WorkerPaymentCreate,
    WorkerPaymentView,
)
from app.services.outbox import enqueue_sync_job

router = APIRouter(tags=["employee records"])


def production_matches(record: ProductionRecord, payload: ProductionCreate, user: User) -> bool:
    return (
        record.created_by == user.id
        and record.challan_number == payload.challan_number
        and record.production_date == payload.production_date
        and record.worker_name == payload.worker_name
        and record.brick_size == payload.brick_size
        and record.quantity_bricks == payload.quantity_bricks
        and record.cage_count == payload.cage_count
        and record.kiln_number == payload.kiln_number
        and record.photo_id == payload.photo_id
    )


def payment_matches(record: WorkerPaymentRecord, payload: WorkerPaymentCreate, user: User) -> bool:
    return (
        record.created_by == user.id
        and record.payment_date == payload.payment_date
        and record.worker_name == payload.worker_name
        and record.payment_type == payload.payment_type
        and record.amount == payload.amount
        and record.payment_info == payload.payment_info
    )


@router.post("/production", response_model=ProductionView, status_code=status.HTTP_201_CREATED)
def create_production(
    payload: ProductionCreate,
    response: Response,
    user: User = Depends(require_permission(FormPermission.PRODUCTION)),
    db: Session = Depends(get_db),
) -> ProductionView:
    existing = db.query(ProductionRecord).filter(ProductionRecord.idempotency_key == payload.idempotency_key).one_or_none()
    if existing is not None:
        if not production_matches(existing, payload, user):
            raise HTTPException(status_code=409, detail="Idempotency key was already used for a different request")
        response.status_code = 200
        return existing

    photo = None
    if payload.photo_id is not None:
        photo = db.query(PhotoAsset).filter(PhotoAsset.id == payload.photo_id).one_or_none()
        if photo is None or photo.created_by != user.id or photo.submission_type != "production" or photo.idempotency_key != payload.idempotency_key:
            raise HTTPException(status_code=422, detail="Photo does not belong to this production submission")
    elif get_settings().require_employee_photos:
        raise HTTPException(status_code=422, detail="A production photograph is required")

    record = ProductionRecord(
        idempotency_key=payload.idempotency_key,
        challan_number=payload.challan_number,
        production_date=payload.production_date,
        worker_name=payload.worker_name,
        brick_size=payload.brick_size,
        quantity_bricks=payload.quantity_bricks,
        cage_count=payload.cage_count,
        kiln_number=payload.kiln_number,
        photo_id=photo.id if photo else None,
        created_by=user.id,
    )
    db.add(record)
    try:
        db.flush()
        enqueue_sync_job(db, submission_type="production", submission_id=record.id, idempotency_key=payload.idempotency_key)
        db.commit()
    except IntegrityError:
        db.rollback()
        existing = db.query(ProductionRecord).filter(ProductionRecord.idempotency_key == payload.idempotency_key).one_or_none()
        if existing is not None and production_matches(existing, payload, user):
            response.status_code = 200
            return existing
        raise HTTPException(status_code=409, detail="Production record could not be saved") from None
    db.refresh(record)
    return record


@router.post("/worker-payments", response_model=WorkerPaymentView, status_code=status.HTTP_201_CREATED)
def create_worker_payment(
    payload: WorkerPaymentCreate,
    response: Response,
    user: User = Depends(require_permission(FormPermission.WORKER_PAYMENT)),
    db: Session = Depends(get_db),
) -> WorkerPaymentView:
    existing = db.query(WorkerPaymentRecord).filter(WorkerPaymentRecord.idempotency_key == payload.idempotency_key).one_or_none()
    if existing is not None:
        if not payment_matches(existing, payload, user):
            raise HTTPException(status_code=409, detail="Idempotency key was already used for a different request")
        response.status_code = 200
        return existing

    record = WorkerPaymentRecord(
        idempotency_key=payload.idempotency_key,
        payment_date=payload.payment_date,
        worker_name=payload.worker_name,
        payment_type=payload.payment_type,
        amount=payload.amount,
        payment_info=payload.payment_info,
        created_by=user.id,
    )
    db.add(record)
    try:
        db.flush()
        enqueue_sync_job(db, submission_type="worker_payment", submission_id=record.id, idempotency_key=payload.idempotency_key)
        db.commit()
    except IntegrityError:
        db.rollback()
        existing = db.query(WorkerPaymentRecord).filter(WorkerPaymentRecord.idempotency_key == payload.idempotency_key).one_or_none()
        if existing is not None and payment_matches(existing, payload, user):
            response.status_code = 200
            return existing
        raise HTTPException(status_code=409, detail="Worker payment could not be saved") from None
    db.refresh(record)
    return record


@router.get("/admin/production", response_model=list[ProductionView])
def list_production(_: User = Depends(require_admin), db: Session = Depends(get_db)) -> list[ProductionView]:
    return db.query(ProductionRecord).order_by(ProductionRecord.production_date.desc(), ProductionRecord.created_at.desc()).all()


@router.get("/admin/worker-payments", response_model=list[WorkerPaymentView])
def list_worker_payments(_: User = Depends(require_admin), db: Session = Depends(get_db)) -> list[WorkerPaymentView]:
    return db.query(WorkerPaymentRecord).order_by(WorkerPaymentRecord.payment_date.desc(), WorkerPaymentRecord.created_at.desc()).all()
