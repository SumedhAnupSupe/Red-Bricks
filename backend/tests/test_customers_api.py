from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.security import hash_password
from app.db.base import Base
from app.db.session import get_db
from app.main import create_app
from app.models.identity import EmployeePermission, FormPermission, User


def build_client() -> TestClient:
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    def override_db():
        with factory() as session:
            yield session

    app = create_app()
    app.dependency_overrides[get_db] = override_db
    with factory() as db:
        admin = User(
            username="admin",
            display_name="Admin",
            password_hash=hash_password("admin-test-password-123"),
            is_admin=True,
        )
        sales = User(
            username="sales",
            display_name="Sales",
            password_hash=hash_password("sales-test-password-123"),
            permissions=[EmployeePermission(permission=FormPermission.SALES)],
        )
        production = User(
            username="production",
            display_name="Production",
            password_hash=hash_password("production-test-password-123"),
            permissions=[EmployeePermission(permission=FormPermission.PRODUCTION)],
        )
        db.add_all([admin, sales, production])
        db.commit()
    return TestClient(app)


def token_for(client: TestClient, username: str, password: str) -> str:
    response = client.post("/api/v1/auth/login", json={"username": username, "password": password})
    assert response.status_code == 200
    return response.json()["access_token"]


def test_admin_can_create_customer_and_sales_employee_sees_only_active_customers() -> None:
    client = build_client()
    admin = token_for(client, "admin", "admin-test-password-123")
    sales = token_for(client, "sales", "sales-test-password-123")
    production = token_for(client, "production", "production-test-password-123")

    created = client.post(
        "/api/v1/admin/customers",
        headers={"Authorization": f"Bearer {admin}"},
        json={"name": "श्री गणेश बिल्डर्स"},
    )
    assert created.status_code == 201
    customer_id = created.json()["id"]

    visible = client.get("/api/v1/customers/active", headers={"Authorization": f"Bearer {sales}"})
    assert visible.status_code == 200
    assert [item["id"] for item in visible.json()] == [customer_id]

    denied = client.get("/api/v1/customers/active", headers={"Authorization": f"Bearer {production}"})
    assert denied.status_code == 403


def test_customer_can_be_deactivated_without_deleting_it() -> None:
    client = build_client()
    admin = token_for(client, "admin", "admin-test-password-123")
    sales = token_for(client, "sales", "sales-test-password-123")
    created = client.post(
        "/api/v1/admin/customers",
        headers={"Authorization": f"Bearer {admin}"},
        json={"name": "ग्राहक अ"},
    )
    customer_id = created.json()["id"]

    updated = client.patch(
        f"/api/v1/admin/customers/{customer_id}",
        headers={"Authorization": f"Bearer {admin}"},
        json={"is_active": False},
    )
    assert updated.status_code == 200
    assert updated.json()["is_active"] is False
    assert client.get("/api/v1/customers/active", headers={"Authorization": f"Bearer {sales}"}).json() == []
    assert client.get("/api/v1/admin/customers", headers={"Authorization": f"Bearer {admin}"}).json()[0]["id"] == customer_id


def test_customer_rates_are_effective_dated_and_append_only() -> None:
    client = build_client()
    admin = token_for(client, "admin", "admin-test-password-123")
    customer = client.post(
        "/api/v1/admin/customers",
        headers={"Authorization": f"Bearer {admin}"},
        json={"name": "ग्राहक ब"},
    ).json()
    url = f"/api/v1/admin/customers/{customer['id']}/rates"
    first = client.post(
        url,
        headers={"Authorization": f"Bearer {admin}"},
        json={"brick_size": "4_inch", "rate_per_1000": "5200.00", "effective_from": "2026-01-01"},
    )
    assert first.status_code == 201
    second = client.post(
        url,
        headers={"Authorization": f"Bearer {admin}"},
        json={"brick_size": "4_inch", "rate_per_1000": "5500.00", "effective_from": "2026-06-01"},
    )
    assert second.status_code == 201
    six_inch = client.post(
        url,
        headers={"Authorization": f"Bearer {admin}"},
        json={"brick_size": "6_inch", "rate_per_1000": "7000.00", "effective_from": "2026-01-01"},
    )
    assert six_inch.status_code == 201
    duplicate = client.post(
        url,
        headers={"Authorization": f"Bearer {admin}"},
        json={"brick_size": "4_inch", "rate_per_1000": "5600.00", "effective_from": "2026-06-01"},
    )
    assert duplicate.status_code == 409

    history = client.get(url, headers={"Authorization": f"Bearer {admin}"})
    assert history.status_code == 200
    assert len(history.json()) == 3
    assert history.json()[0]["effective_from"] == "2026-06-01"
    assert history.json()[0]["rate_per_1000"] == "5500.00"


def test_applicable_rate_uses_latest_rate_not_after_sale_date() -> None:
    from datetime import date
    from decimal import Decimal

    from sqlalchemy import create_engine
    from sqlalchemy.orm import Session

    from app.db.base import Base
    from app.models.customer import BrickSize, Customer, CustomerRate
    from app.services.rates import applicable_rate

    engine = create_engine("sqlite+pysqlite:///:memory:")
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        customer = Customer(name="Rate lookup customer")
        db.add(customer)
        db.flush()
        db.add_all(
            [
                CustomerRate(
                    customer_id=customer.id,
                    brick_size=BrickSize.FOUR_INCH,
                    rate_per_1000=Decimal("5000.00"),
                    effective_from=date(2026, 1, 1),
                ),
                CustomerRate(
                    customer_id=customer.id,
                    brick_size=BrickSize.FOUR_INCH,
                    rate_per_1000=Decimal("5400.00"),
                    effective_from=date(2026, 5, 1),
                ),
                CustomerRate(
                    customer_id=customer.id,
                    brick_size=BrickSize.FOUR_INCH,
                    rate_per_1000=Decimal("5700.00"),
                    effective_from=date(2026, 9, 1),
                ),
                CustomerRate(
                    customer_id=customer.id,
                    brick_size=BrickSize.SIX_INCH,
                    rate_per_1000=Decimal("7000.00"),
                    effective_from=date(2026, 1, 1),
                ),
            ]
        )
        db.commit()

        april = applicable_rate(db, customer.id, BrickSize.FOUR_INCH, date(2026, 4, 30))
        july = applicable_rate(db, customer.id, BrickSize.FOUR_INCH, date(2026, 7, 1))
        before_first_rate = applicable_rate(db, customer.id, BrickSize.FOUR_INCH, date(2025, 12, 31))
        six_inch = applicable_rate(db, customer.id, BrickSize.SIX_INCH, date(2026, 7, 1))

        assert april is not None and april.rate_per_1000 == Decimal("5000.00")
        assert july is not None and july.rate_per_1000 == Decimal("5400.00")
        assert before_first_rate is None
        assert six_inch is not None and six_inch.rate_per_1000 == Decimal("7000.00")
