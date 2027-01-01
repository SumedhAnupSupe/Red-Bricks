from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import require_admin, require_permission
from app.db.session import get_db
from app.models.customer import Customer, CustomerRate, CustomerSite, SiteRate
from app.models.identity import FormPermission, User
from app.schemas.customers import (
    CustomerCreate,
    CustomerRateCreate,
    CustomerRateView,
    CustomerUpdate,
    CustomerView,
    SiteRateView,
    SiteView,
)

router = APIRouter(tags=["customers"])


@router.get("/customers/active", response_model=list[CustomerView])
def active_customers(
    _: User = Depends(require_permission(FormPermission.SALES)),
    db: Session = Depends(get_db),
) -> list[CustomerView]:
    return db.query(Customer).filter(Customer.is_active.is_(True)).order_by(Customer.name.asc()).all()


@router.get("/admin/customers", response_model=list[CustomerView])
def list_customers(
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> list[CustomerView]:
    return db.query(Customer).order_by(Customer.name.asc()).all()


@router.post("/admin/customers", response_model=CustomerView, status_code=status.HTTP_201_CREATED)
def create_customer(
    payload: CustomerCreate,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> CustomerView:
    customer = Customer(name=payload.name.strip())
    db.add(customer)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Customer name already exists") from None
    db.refresh(customer)
    return customer


@router.patch("/admin/customers/{customer_id}", response_model=CustomerView)
def update_customer(
    customer_id: UUID,
    payload: CustomerUpdate,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> CustomerView:
    customer = db.query(Customer).filter(Customer.id == customer_id).one_or_none()
    if customer is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Customer not found")

    changes = payload.model_dump(exclude_unset=True)
    if changes.get("name") is not None:
        customer.name = changes["name"].strip()
    if changes.get("is_active") is not None:
        customer.is_active = changes["is_active"]
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Customer name already exists") from None
    db.refresh(customer)
    return customer


@router.get("/admin/customers/{customer_id}/rates", response_model=list[CustomerRateView])
def list_customer_rates(
    customer_id: UUID,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> list[CustomerRateView]:
    if db.query(Customer.id).filter(Customer.id == customer_id).one_or_none() is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Customer not found")
    return (
        db.query(CustomerRate)
        .filter(CustomerRate.customer_id == customer_id)
        .order_by(CustomerRate.effective_from.desc(), CustomerRate.brick_size.asc())
        .all()
    )


@router.post(
    "/admin/customers/{customer_id}/rates",
    response_model=CustomerRateView,
    status_code=status.HTTP_201_CREATED,
)
def add_customer_rate(
    customer_id: UUID,
    payload: CustomerRateCreate,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> CustomerRateView:
    if db.query(Customer.id).filter(Customer.id == customer_id).one_or_none() is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Customer not found")

    rate = CustomerRate(
        customer_id=customer_id,
        brick_size=payload.brick_size,
        rate_per_1000=payload.rate_per_1000,
        effective_from=payload.effective_from,
    )
    db.add(rate)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A rate for this customer, brick size and effective date already exists",
        ) from None
    db.refresh(rate)
    return rate


def _site(db, customer_id, site_id):
    site = db.query(CustomerSite).filter(CustomerSite.customer_id == customer_id, CustomerSite.id == site_id).one_or_none()
    if site is None:
        raise HTTPException(status_code=404, detail="Site not found for this customer")
    return site


@router.get("/customers/{customer_id}/sites/active", response_model=list[SiteView])
def active_sites(customer_id: UUID, _: User = Depends(require_permission(FormPermission.SALES)), db: Session = Depends(get_db)):
    customer = db.get(Customer, customer_id)
    if customer is None or not customer.is_active:
        raise HTTPException(status_code=404, detail="Customer unavailable")
    return db.query(CustomerSite).filter(CustomerSite.customer_id == customer_id, CustomerSite.is_active.is_(True)).order_by(CustomerSite.name).all()


@router.get("/admin/customers/{customer_id}/sites", response_model=list[SiteView])
def list_sites(customer_id: UUID, _: User = Depends(require_admin), db: Session = Depends(get_db)):
    if db.get(Customer, customer_id) is None:
        raise HTTPException(status_code=404, detail="Customer not found")
    return db.query(CustomerSite).filter(CustomerSite.customer_id == customer_id).order_by(CustomerSite.name).all()


@router.post("/admin/customers/{customer_id}/sites", response_model=SiteView, status_code=201)
def create_site(customer_id: UUID, payload: CustomerCreate, _: User = Depends(require_admin), db: Session = Depends(get_db)):
    if db.get(Customer, customer_id) is None:
        raise HTTPException(status_code=404, detail="Customer not found")
    site = CustomerSite(customer_id=customer_id, name=payload.name)
    db.add(site)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Site name already exists for this customer") from None
    db.refresh(site)
    return site


@router.patch("/admin/customers/{customer_id}/sites/{site_id}", response_model=SiteView)
def update_site(customer_id: UUID, site_id: UUID, payload: CustomerUpdate, _: User = Depends(require_admin), db: Session = Depends(get_db)):
    site = _site(db, customer_id, site_id)
    for key, value in payload.model_dump(exclude_unset=True).items():
        if value is not None:
            setattr(site, key, value)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Site name already exists for this customer") from None
    db.refresh(site)
    return site


@router.get("/admin/customers/{customer_id}/sites/{site_id}/rates", response_model=list[SiteRateView])
def list_site_rates(customer_id: UUID, site_id: UUID, _: User = Depends(require_admin), db: Session = Depends(get_db)):
    _site(db, customer_id, site_id)
    return db.query(SiteRate).filter(SiteRate.site_id == site_id).order_by(SiteRate.effective_from.desc(), SiteRate.brick_size).all()


@router.post("/admin/customers/{customer_id}/sites/{site_id}/rates", response_model=SiteRateView, status_code=201)
def add_site_rate(customer_id: UUID, site_id: UUID, payload: CustomerRateCreate, _: User = Depends(require_admin), db: Session = Depends(get_db)):
    _site(db, customer_id, site_id)
    rate = SiteRate(site_id=site_id, **payload.model_dump())
    db.add(rate)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="A rate already exists for this site, size and date") from None
    db.refresh(rate)
    return rate
