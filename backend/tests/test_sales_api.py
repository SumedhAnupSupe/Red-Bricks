from datetime import date
from decimal import Decimal
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.security import hash_password
from app.db.base import Base
from app.db.session import get_db
from app.main import create_app
from app.models.customer import BrickSize, Customer, CustomerRate
from app.models.identity import EmployeePermission, FormPermission, User


def setup_client() -> tuple[TestClient, str, str, str]:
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
        admin = User(username="admin", display_name="Admin", password_hash=hash_password("admin-test-password-123"), is_admin=True)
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
        customer = Customer(name="Test Customer")
        db.add_all([admin, sales, production, customer])
        db.flush()
        db.add_all([
            CustomerRate(customer_id=customer.id, brick_size=BrickSize.FOUR_INCH, rate_per_1000=Decimal("5100.00"), effective_from=date(2026, 1, 1)),
            CustomerRate(customer_id=customer.id, brick_size=BrickSize.SIX_INCH, rate_per_1000=Decimal("7100.00"), effective_from=date(2026, 1, 1)),
        ])
        db.commit()
        customer_id = str(customer.id)

    def login(username: str) -> str:
        response = TestClient(app).post("/api/v1/auth/login", json={"username": username, "password": f"{username}-test-password-123"})
        assert response.status_code == 200
        return response.json()["access_token"]

    return TestClient(app), login("sales"), login("admin"), login("production")


def test_sales_employee_can_submit_and_rate_snapshot_is_preserved() -> None:
    client, sales_token, admin_token, _ = setup_client()
    key = str(uuid4())
    payload = {
        "idempotency_key": key,
        "challan_number": "RB-1001",
        "sale_date": "2026-04-10",
        "vehicle_number": "MH-15-AB-1234",
        "brick_size": "6_inch",
        "has_additional_4_inch": True,
        "customer_id": "11111111-1111-1111-1111-111111111111",
        "quantity_4_inch": 1200,
        "kiln_4_inch": "4-1",
        "quantity_6_inch": 500,
        "kiln_6_inch": "6-1",
    }
    # Resolve the seeded customer from the sales-visible list.
    customers = client.get("/api/v1/customers/active", headers={"Authorization": f"Bearer {sales_token}"})
    payload["customer_id"] = customers.json()[0]["id"]
    created = client.post("/api/v1/sales", json=payload, headers={"Authorization": f"Bearer {sales_token}"})
    assert created.status_code == 201
    assert created.json()["rate_4_inch_snapshot"] == "5100.00"
    assert created.json()["rate_6_inch_snapshot"] == "7100.00"
    jobs = client.get("/api/v1/admin/sync-jobs", headers={"Authorization": f"Bearer {admin_token}"})
    assert jobs.status_code == 200
    assert len(jobs.json()) == 1
    assert jobs.json()[0]["submission_type"] == "sales"
    assert jobs.json()[0]["submission_id"] == created.json()["id"]
    assert jobs.json()[0]["status"] == "pending"


def test_idempotent_retry_returns_original_sale_not_duplicate() -> None:
    client, sales_token, _, _ = setup_client()
    customer_id = client.get("/api/v1/customers/active", headers={"Authorization": f"Bearer {sales_token}"}).json()[0]["id"]
    payload = {
        "idempotency_key": str(uuid4()),
        "challan_number": "RB-1002",
        "sale_date": "2026-05-01",
        "vehicle_number": "MH-15-AB-1234",
        "brick_size": "4_inch",
        "customer_id": customer_id,
        "quantity_4_inch": 100,
        "kiln_4_inch": "4-1",
    }
    headers = {"Authorization": f"Bearer {sales_token}"}
    first = client.post("/api/v1/sales", json=payload, headers=headers)
    retry = client.post("/api/v1/sales", json=payload, headers=headers)
    assert first.status_code == 201
    assert retry.status_code == 200
    assert retry.json()["id"] == first.json()["id"]


def test_sales_submission_rejects_inactive_customer() -> None:
    client, sales_token, admin_token, _ = setup_client()
    customer_id = client.get("/api/v1/customers/active", headers={"Authorization": f"Bearer {sales_token}"}).json()[0]["id"]
    client.patch(f"/api/v1/admin/customers/{customer_id}", json={"is_active": False}, headers={"Authorization": f"Bearer {admin_token}"})
    payload = {
        "idempotency_key": str(uuid4()),
        "challan_number": "RB-1003",
        "sale_date": "2026-05-01",
        "vehicle_number": "MH-15-AB-1234",
        "brick_size": "4_inch",
        "customer_id": customer_id,
        "quantity_4_inch": 100,
        "kiln_4_inch": "4-1",
    }
    assert client.post("/api/v1/sales", json=payload, headers={"Authorization": f"Bearer {sales_token}"}).status_code == 422


def test_non_sales_employee_cannot_submit_sale() -> None:
    client, _, _, production_token = setup_client()
    payload = {
        "idempotency_key": str(uuid4()),
        "challan_number": "RB-1004",
        "sale_date": "2026-05-01",
        "vehicle_number": "MH-15-AB-1234",
        "brick_size": "4_inch",
        "customer_id": "11111111-1111-1111-1111-111111111111",
        "quantity_4_inch": 100,
        "kiln_4_inch": "4-1",
    }
    response = client.post("/api/v1/sales", json=payload, headers={"Authorization": f"Bearer {production_token}"})
    assert response.status_code == 403



def test_sale_requires_a_rate_effective_on_sale_date() -> None:
    client, sales_token, admin_token, _ = setup_client()
    customer = client.post(
        "/api/v1/admin/customers",
        json={"name": "No Rate Customer"},
        headers={"Authorization": f"Bearer {admin_token}"},
    ).json()
    payload = {
        "idempotency_key": str(uuid4()),
        "challan_number": "RB-1005",
        "sale_date": "2025-12-31",
        "vehicle_number": "MH-15-AB-1234",
        "brick_size": "4_inch",
        "customer_id": customer["id"],
        "quantity_4_inch": 100,
        "kiln_4_inch": "4-1",
    }
    response = client.post(
        "/api/v1/sales",
        json=payload,
        headers={"Authorization": f"Bearer {sales_token}"},
    )
    assert response.status_code == 409
    assert response.json()["detail"] == "No effective 4-inch rate exists for the sale date"


def test_sale_keeps_rate_snapshot_after_future_rate_change() -> None:
    client, sales_token, admin_token, _ = setup_client()
    customer_id = client.get(
        "/api/v1/customers/active",
        headers={"Authorization": f"Bearer {sales_token}"},
    ).json()[0]["id"]
    sale_payload = {
        "idempotency_key": str(uuid4()),
        "challan_number": "RB-1006",
        "sale_date": "2026-04-10",
        "vehicle_number": "MH-15-AB-1234",
        "brick_size": "4_inch",
        "customer_id": customer_id,
        "quantity_4_inch": 200,
        "kiln_4_inch": "4-1",
    }
    headers = {"Authorization": f"Bearer {sales_token}"}
    created = client.post("/api/v1/sales", json=sale_payload, headers=headers)
    assert created.status_code == 201

    rate_change = client.post(
        f"/api/v1/admin/customers/{customer_id}/rates",
        json={"brick_size": "4_inch", "rate_per_1000": "6000.00", "effective_from": "2026-06-01"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert rate_change.status_code == 201

    listed = client.get("/api/v1/admin/sales", headers={"Authorization": f"Bearer {admin_token}"})
    saved = next(item for item in listed.json() if item["id"] == created.json()["id"])
    assert saved["rate_4_inch_snapshot"] == "5100.00"


def test_sale_validation_rejects_missing_kiln_and_empty_quantities() -> None:
    client, sales_token, _, _ = setup_client()
    customer_id = client.get(
        "/api/v1/customers/active",
        headers={"Authorization": f"Bearer {sales_token}"},
    ).json()[0]["id"]
    headers = {"Authorization": f"Bearer {sales_token}"}
    base = {
        "idempotency_key": str(uuid4()),
        "challan_number": "RB-1007",
        "sale_date": "2026-05-01",
        "vehicle_number": "MH-15-AB-1234",
        "brick_size": "4_inch",
        "customer_id": customer_id,
    }
    empty = client.post("/api/v1/sales", json=base, headers=headers)
    assert empty.status_code == 422
    missing_kiln = client.post(
        "/api/v1/sales",
        json={**base, "idempotency_key": str(uuid4()), "quantity_4_inch": 20},
        headers=headers,
    )
    assert missing_kiln.status_code == 422


def test_idempotency_key_cannot_be_reused_for_changed_payload() -> None:
    client, sales_token, _, _ = setup_client()
    customer_id = client.get(
        "/api/v1/customers/active",
        headers={"Authorization": f"Bearer {sales_token}"},
    ).json()[0]["id"]
    payload = {
        "idempotency_key": str(uuid4()),
        "challan_number": "RB-1008",
        "sale_date": "2026-05-01",
        "vehicle_number": "MH-15-AB-1234",
        "brick_size": "4_inch",
        "customer_id": customer_id,
        "quantity_4_inch": 100,
        "kiln_4_inch": "4-1",
    }
    headers = {"Authorization": f"Bearer {sales_token}"}
    first = client.post("/api/v1/sales", json=payload, headers=headers)
    changed = client.post(
        "/api/v1/sales",
        json={**payload, "quantity_4_inch": 101},
        headers=headers,
    )
    assert first.status_code == 201
    assert changed.status_code == 409

def test_six_inch_sale_without_additional_four_inch_bricks() -> None:
    client, sales_token, admin_token, _ = setup_client()
    customer_id = client.get(
        "/api/v1/customers/active",
        headers={"Authorization": f"Bearer {sales_token}"},
    ).json()[0]["id"]
    payload = {
        "idempotency_key": str(uuid4()),
        "challan_number": "RB-1009",
        "sale_date": "2026-05-02",
        "vehicle_number": "MH-15-CD-5678",
        "brick_size": "6_inch",
        "has_additional_4_inch": False,
        "customer_id": customer_id,
        "quantity_6_inch": 750,
        "kiln_6_inch": "6-2",
    }
    created = client.post(
        "/api/v1/sales",
        json=payload,
        headers={"Authorization": f"Bearer {sales_token}"},
    )
    assert created.status_code == 201
    assert created.json()["quantity_4_inch"] == 0
    assert created.json()["kiln_4_inch"] is None
    assert created.json()["rate_4_inch_snapshot"] is None
    assert created.json()["rate_6_inch_snapshot"] == "7100.00"

    jobs = client.get(
        "/api/v1/admin/sync-jobs",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert jobs.status_code == 200
    assert len(jobs.json()) == 1


def test_sync_jobs_are_admin_only_and_pending_jobs_cannot_be_retried() -> None:
    client, sales_token, admin_token, _ = setup_client()
    customer_id = client.get(
        "/api/v1/customers/active",
        headers={"Authorization": f"Bearer {sales_token}"},
    ).json()[0]["id"]
    sale = client.post(
        "/api/v1/sales",
        json={
            "idempotency_key": str(uuid4()),
            "challan_number": "RB-1010",
            "sale_date": "2026-05-03",
            "vehicle_number": "MH-15-EF-9012",
            "brick_size": "4_inch",
            "customer_id": customer_id,
            "quantity_4_inch": 50,
            "kiln_4_inch": "4-1",
        },
        headers={"Authorization": f"Bearer {sales_token}"},
    )
    assert sale.status_code == 201

    forbidden = client.get(
        "/api/v1/admin/sync-jobs",
        headers={"Authorization": f"Bearer {sales_token}"},
    )
    assert forbidden.status_code == 403

    jobs = client.get(
        "/api/v1/admin/sync-jobs",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert jobs.status_code == 200
    job_id = jobs.json()[0]["id"]
    retry = client.post(
        f"/api/v1/admin/sync-jobs/{job_id}/retry",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert retry.status_code == 409
