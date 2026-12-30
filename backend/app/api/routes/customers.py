from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import require_admin, require_permission
from app.db.session import get_db
from app.models.customer import Customer, CustomerRate, FormPermission
from app.models.identity import User
from app.schemas.customers import CustomerCreate, CustomerRateCreate, CustomerRateView, CustomerUpdate, CustomerView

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
