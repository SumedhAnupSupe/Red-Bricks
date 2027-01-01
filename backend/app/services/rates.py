from datetime import date
from uuid import UUID

from sqlalchemy.orm import Session

from app.models.customer import BrickSize, CustomerRate


def applicable_rate(
    db: Session,
    customer_id: UUID,
    brick_size: BrickSize,
    sale_date: date,
) -> CustomerRate | None:
    """Return the latest rate effective on or before the sale date."""
    return (
        db.query(CustomerRate)
        .filter(
            CustomerRate.customer_id == customer_id,
            CustomerRate.brick_size == brick_size,
            CustomerRate.effective_from <= sale_date,
        )
        .order_by(CustomerRate.effective_from.desc())
        .first()
    )


def applicable_site_rate(db: Session, site_id: UUID, brick_size: BrickSize, sale_date: date):
    from app.models.customer import SiteRate
    return db.query(SiteRate).filter(
        SiteRate.site_id == site_id, SiteRate.brick_size == brick_size,
        SiteRate.effective_from <= sale_date,
    ).order_by(SiteRate.effective_from.desc()).first()
