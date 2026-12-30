from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.security import hash_password
from app.db.base import Base
from app.db.session import get_db
from app.main import create_app
from app.models.identity import EmployeePermission, FormPermission, User


def setup_client() -> tuple[TestClient, str, str, str, str]:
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
        production = User(
            username="production",
            display_name="Production",
            password_hash=hash_password("production-test-password-123"),
            permissions=[EmployeePermission(permission=FormPermission.PRODUCTION)],
        )
        payment = User(
            username="payment",
            display_name="Payment",
            password_hash=hash_password("payment-test-password-123"),
            permissions=[EmployeePermission(permission=FormPermission.WORKER_PAYMENT)],
        )
        sales = User(
            username="sales",
            display_name="Sales",
            password_hash=hash_password("sales-test-password-123"),
            permissions=[EmployeePermission(permission=FormPermission.SALES)],
        )
        db.add_all([admin, production, payment, sales])
        db.commit()

    def login(username: str) -> str:
        response = TestClient(app).post(
            "/api/v1/auth/login",
            json={"username": username, "password": f"{username}-test-password-123"},
        )
        assert response.status_code == 200
        return response.json()["access_token"]

    return TestClient(app), login("production"), login("payment"), login("admin"), login("sales")


def test_production_employee_can_submit_and_admin_can_review() -> None:
    client, production_token, _, admin_token, _ = setup_client()
    payload = {
        "idempotency_key": str(uuid4()),
        "challan_number": "PROD-101",
        "production_date": "2026-12-30",
        "worker_name": "छगन",
        "brick_size": "6_inch",
        "quantity_bricks": 12500,
        "cage_count": 25,
        "kiln_number": "6-inch-1",
    }
    created = client.post(
        "/api/v1/production",
        json=payload,
        headers={"Authorization": f"Bearer {production_token}"},
    )
    assert created.status_code == 201
    assert created.json()["quantity_bricks"] == 12500
    reviewed = client.get("/api/v1/admin/production", headers={"Authorization": f"Bearer {admin_token}"})
    assert reviewed.status_code == 200
    assert reviewed.json()[0]["id"] == created.json()["id"]
    jobs = client.get("/api/v1/admin/sync-jobs", headers={"Authorization": f"Bearer {admin_token}"})
    assert jobs.status_code == 200
    assert jobs.json()[0]["submission_type"] == "worker_payment"
    jobs = client.get("/api/v1/admin/sync-jobs", headers={"Authorization": f"Bearer {admin_token}"})
    assert jobs.status_code == 200
    assert jobs.json()[0]["submission_type"] == "production"


def test_worker_payment_employee_can_submit_and_admin_can_review() -> None:
    client, _, payment_token, admin_token, _ = setup_client()
    payload = {
        "idempotency_key": str(uuid4()),
        "payment_date": "2026-12-30",
        "worker_name": "देवीदास",
        "payment_type": "advance",
        "amount": "1500.00",
        "payment_info": "रोख",
    }
    created = client.post(
        "/api/v1/worker-payments",
        json=payload,
        headers={"Authorization": f"Bearer {payment_token}"},
    )
    assert created.status_code == 201
    assert created.json()["amount"] == "1500.00"
    reviewed = client.get("/api/v1/admin/worker-payments", headers={"Authorization": f"Bearer {admin_token}"})
    assert reviewed.status_code == 200
    assert reviewed.json()[0]["id"] == created.json()["id"]


def test_form_permissions_are_enforced_independently() -> None:
    client, production_token, payment_token, _, sales_token = setup_client()
    production_payload = {
        "idempotency_key": str(uuid4()),
        "challan_number": "PROD-102",
        "production_date": "2026-12-30",
        "worker_name": "भाऊराव",
        "brick_size": "4_inch",
        "quantity_bricks": 8000,
        "cage_count": 16,
        "kiln_number": "4-inch-3",
    }
    payment_payload = {
        "idempotency_key": str(uuid4()),
        "payment_date": "2026-12-30",
        "worker_name": "भाऊराव",
        "payment_type": "weekly_salary",
        "amount": "3200.00",
    }
    assert client.post(
        "/api/v1/production",
        json=production_payload,
        headers={"Authorization": f"Bearer {payment_token}"},
    ).status_code == 403
    assert client.post(
        "/api/v1/worker-payments",
        json=payment_payload,
        headers={"Authorization": f"Bearer {production_token}"},
    ).status_code == 403
    assert client.post(
        "/api/v1/production",
        json=production_payload,
        headers={"Authorization": f"Bearer {sales_token}"},
    ).status_code == 403


def test_worker_payment_rejects_zero_or_negative_amounts() -> None:
    client, _, payment_token, _, _ = setup_client()
    payload = {
        "idempotency_key": str(uuid4()),
        "payment_date": "2026-12-30",
        "worker_name": "भास्कर",
        "payment_type": "advance",
        "amount": "0.00",
    }
    response = client.post(
        "/api/v1/worker-payments",
        json=payload,
        headers={"Authorization": f"Bearer {payment_token}"},
    )
    assert response.status_code == 422


def test_production_retry_is_idempotent() -> None:
    client, production_token, _, _, _ = setup_client()
    payload = {
        "idempotency_key": str(uuid4()),
        "challan_number": "PROD-103",
        "production_date": "2026-12-30",
        "worker_name": "विष्णू",
        "brick_size": "6_inch",
        "quantity_bricks": 9000,
        "cage_count": 18,
        "kiln_number": "6-inch-2",
    }
    headers = {"Authorization": f"Bearer {production_token}"}
    first = client.post("/api/v1/production", json=payload, headers=headers)
    retry = client.post("/api/v1/production", json=payload, headers=headers)
    assert first.status_code == 201
    assert retry.status_code == 200
    assert first.json()["id"] == retry.json()["id"]


def test_payment_retry_is_idempotent() -> None:
    client, _, payment_token, _, _ = setup_client()
    payload = {
        "idempotency_key": str(uuid4()),
        "payment_date": "2026-12-30",
        "worker_name": "शिवराम",
        "payment_type": "weekly_salary",
        "amount": "2800.00",
    }
    headers = {"Authorization": f"Bearer {payment_token}"}
    first = client.post("/api/v1/worker-payments", json=payload, headers=headers)
    retry = client.post("/api/v1/worker-payments", json=payload, headers=headers)
    assert first.status_code == 201
    assert retry.status_code == 200
    assert first.json()["id"] == retry.json()["id"]
