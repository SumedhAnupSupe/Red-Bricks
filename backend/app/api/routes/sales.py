from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import require_admin, require_permission
from app.core.config import get_settings
from app.db.session import get_db
from app.models.customer import BrickSize, Customer, CustomerSite
from app.models.identity import FormPermission, User
from app.models.photos import PhotoAsset
from app.models.sales import SaleRecord
from app.schemas.sales import SaleCreate, SaleView
from app.services.outbox import enqueue_sync_job
from app.services.rates import applicable_rate, applicable_site_rate

router = APIRouter(tags=["sales"])


def matches_request(sale: SaleRecord, payload: SaleCreate, user: User) -> bool:
    return (
        sale.created_by == user.id
        and sale.challan_number == payload.challan_number
        and sale.sale_date == payload.sale_date
        and sale.vehicle_number == payload.vehicle_number
        and sale.customer_id == payload.customer_id
        and sale.site_id == payload.site_id
        and sale.brick_size == payload.brick_size
        and sale.has_additional_4_inch == payload.has_additional_4_inch
        and sale.quantity_4_inch == payload.quantity_4_inch
        and sale.kiln_4_inch == payload.kiln_4_inch
        and sale.quantity_6_inch == payload.quantity_6_inch
        and sale.kiln_6_inch == payload.kiln_6_inch
        and sale.photo_id == payload.photo_id
    )


@router.post("/sales", response_model=SaleView, status_code=status.HTTP_201_CREATED)
def create_sale(
    payload: SaleCreate,
    response: Response,
    user: User = Depends(require_permission(FormPermission.SALES)),
    db: Session = Depends(get_db),
) -> SaleView:
    existing = (
        db.query(SaleRecord)
        .filter(SaleRecord.idempotency_key == payload.idempotency_key)
        .one_or_none()
    )
    if existing is not None:
        if not matches_request(existing, payload, user):
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Idempotency key was already used for a different request")
        response.status_code = status.HTTP_200_OK
        return existing

    customer = db.query(Customer).filter(Customer.id == payload.customer_id).one_or_none()
    if customer is None or not customer.is_active:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Customer is unavailable")

    site = None
    if payload.site_id is not None:
        site = db.query(CustomerSite).filter(CustomerSite.id == payload.site_id, CustomerSite.customer_id == customer.id, CustomerSite.is_active.is_(True)).one_or_none()
        if site is None:
            raise HTTPException(status_code=422, detail="Site is unavailable for this customer")
    elif db.query(CustomerSite.id).filter(CustomerSite.customer_id == customer.id).first():
        raise HTTPException(status_code=422, detail="Select a site for this customer")

    def rate_for(size):
        if site is not None:
            return applicable_site_rate(db, site.id, size, payload.sale_date)
        # Compatibility for legacy clients/customers before sites are configured.
        return applicable_rate(db, customer.id, size, payload.sale_date)

    rate_4 = None
    rate_6 = None
    if payload.quantity_4_inch:
        rate_4 = rate_for(BrickSize.FOUR_INCH)
        if rate_4 is None:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="No effective 4-inch rate exists for the sale date")
    if payload.quantity_6_inch:
        rate_6 = rate_for(BrickSize.SIX_INCH)
        if rate_6 is None:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="No effective 6-inch rate exists for the sale date")

    photo = None
    if payload.photo_id is not None:
        photo = db.query(PhotoAsset).filter(PhotoAsset.id == payload.photo_id).one_or_none()
        if photo is None or photo.created_by != user.id or photo.submission_type != "sales" or photo.idempotency_key != payload.idempotency_key:
            raise HTTPException(status_code=422, detail="Photo does not belong to this sales submission")
    elif get_settings().require_employee_photos:
        raise HTTPException(status_code=422, detail="A sales photograph is required")

    sale = SaleRecord(
        idempotency_key=payload.idempotency_key,
        challan_number=payload.challan_number,
        sale_date=payload.sale_date,
        vehicle_number=payload.vehicle_number,
        customer_id=customer.id,
        site_id=site.id if site else None,
        site_name_snapshot=site.name if site else None,
        brick_size=payload.brick_size,
        has_additional_4_inch=payload.has_additional_4_inch,
        quantity_4_inch=payload.quantity_4_inch,
        kiln_4_inch=payload.kiln_4_inch,
        quantity_6_inch=payload.quantity_6_inch,
        kiln_6_inch=payload.kiln_6_inch,
        rate_4_inch_snapshot=rate_4.rate_per_1000 if rate_4 else None,
        rate_6_inch_snapshot=rate_6.rate_per_1000 if rate_6 else None,
        photo_id=photo.id if photo else None,
        created_by=user.id,
    )
    db.add(sale)
    try:
        db.flush()
        enqueue_sync_job(db, submission_type="sales", submission_id=sale.id, idempotency_key=payload.idempotency_key)
        db.commit()
    except IntegrityError:
        db.rollback()
        existing = (
            db.query(SaleRecord)
            .filter(SaleRecord.idempotency_key == payload.idempotency_key)
            .one_or_none()
        )
        if existing is not None and matches_request(existing, payload, user):
            response.status_code = status.HTTP_200_OK
            return existing
        if existing is not None:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Idempotency key was already used for a different request") from None
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Sale could not be saved") from None
    db.refresh(sale)
    return sale


@router.get("/admin/sales", response_model=list[SaleView])
def list_sales(
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> list[SaleView]:
    return db.query(SaleRecord).order_by(SaleRecord.sale_date.desc(), SaleRecord.created_at.desc()).all()
