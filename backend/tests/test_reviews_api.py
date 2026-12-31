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


def setup_review_client() -> tuple[TestClient, str, str, str]:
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
            username="review-admin",
            display_name="Review Admin",
            password_hash=hash_password("review-admin-password-123"),
            is_admin=True,
        )
        employee = User(
            username="review-production",
            display_name="Production Employee",
            password_hash=hash_password("review-production-password-123"),
            permissions=[EmployeePermission(permission=FormPermission.PRODUCTION)],
        )
        db.add_all([admin, employee])
        db.commit()

    def login(username: str, password: str) -> str:
        response = TestClient(app).post(
            "/api/v1/auth/login", json={"username": username, "password": password}
        )
        assert response.status_code == 200
        return response.json()["access_token"]

    return (
        TestClient(app),
        login("review-admin", "review-admin-password-123"),
        login("review-production", "review-production-password-123"),
    )


def test_admin_review_decision_is_audited_and_history_is_readable() -> None:
    client, admin_token, employee_token = setup_review_client()
    submitted = client.post(
        "/api/v1/production",
        headers={"Authorization": f"Bearer {employee_token}"},
        json={
            "idempotency_key": str(uuid4()),
            "challan_number": "AUDIT-001",
            "production_date": "2026-12-31",
            "worker_name": "गणेश",
            "brick_size": "4_inch",
            "quantity_bricks": 2000,
            "cage_count": 4,
            "kiln_number": "भट्टी-१",
        },
    )
    assert submitted.status_code == 201
    submission_id = submitted.json()["id"]
    headers = {"Authorization": f"Bearer {admin_token}"}

    decision = client.patch(
        f"/api/v1/admin/reviews/production/{submission_id}",
        headers=headers,
        json={"status": "approved", "reason": "तपासणी पूर्ण; नोंद योग्य आहे."},
    )
    assert decision.status_code == 200
    assert decision.json()["review_status"] == "approved"
    assert decision.json()["review_note"] == "तपासणी पूर्ण; नोंद योग्य आहे."

    history = client.get(
        f"/api/v1/admin/reviews/production/{submission_id}/history", headers=headers
    )
    assert history.status_code == 200
    assert len(history.json()) == 1
    assert history.json()[0]["action"] == "review_approved"
    assert history.json()[0]["before_state"]["review_status"] == "pending"
    assert history.json()[0]["after_state"]["review_status"] == "approved"


def test_employee_cannot_make_or_read_admin_review_decisions() -> None:
    client, _, employee_token = setup_review_client()
    headers = {"Authorization": f"Bearer {employee_token}"}
    submission_id = str(uuid4())
    decision = client.patch(
        f"/api/v1/admin/reviews/production/{submission_id}",
        headers=headers,
        json={"status": "approved", "reason": "Valid reason"},
    )
    history = client.get(
        f"/api/v1/admin/reviews/production/{submission_id}/history", headers=headers
    )
    assert decision.status_code == 403
    assert history.status_code == 403


def test_review_requires_reason_and_valid_submission_type() -> None:
    client, admin_token, _ = setup_review_client()
    headers = {"Authorization": f"Bearer {admin_token}"}
    invalid_reason = client.patch(
        f"/api/v1/admin/reviews/sales/{uuid4()}",
        headers=headers,
        json={"status": "rejected", "reason": "  "},
    )
    invalid_type = client.patch(
        f"/api/v1/admin/reviews/unknown/{uuid4()}",
        headers=headers,
        json={"status": "approved", "reason": "Checked"},
    )
    assert invalid_reason.status_code == 422
    assert invalid_type.status_code == 404


def test_admin_correction_validates_resets_review_and_audits_full_record() -> None:
    client, admin_token, employee_token = setup_review_client()
    submitted = client.post(
        "/api/v1/production",
        headers={"Authorization": f"Bearer {employee_token}"},
        json={
            "idempotency_key": str(uuid4()),
            "challan_number": "CORRECT-001",
            "production_date": "2026-12-31",
            "worker_name": "गणेश",
            "brick_size": "4_inch",
            "quantity_bricks": 2000,
            "cage_count": 4,
            "kiln_number": "भट्टी-१",
        },
    )
    assert submitted.status_code == 201
    submission_id = submitted.json()["id"]
    headers = {"Authorization": f"Bearer {admin_token}"}
    approved = client.patch(
        f"/api/v1/admin/reviews/production/{submission_id}",
        headers=headers,
        json={"status": "approved", "reason": "मूळ नोंद तपासली."},
    )
    assert approved.status_code == 200

    corrected = client.patch(
        f"/api/v1/admin/corrections/production/{submission_id}",
        headers=headers,
        json={
            "changes": {"quantity_bricks": 2500, "cage_count": 5},
            "reason": "नोंदवहीशी तुलना करून प्रमाण दुरुस्त केले.",
        },
    )
    assert corrected.status_code == 200
    assert corrected.json()["record"]["quantity_bricks"] == 2500
    assert corrected.json()["record"]["cage_count"] == 5
    assert corrected.json()["record"]["review_status"] == "pending"
    assert corrected.json()["record"]["reviewed_by"] is None

    history = client.get(
        f"/api/v1/admin/reviews/production/{submission_id}/history", headers=headers
    )
    assert history.status_code == 200
    assert [entry["action"] for entry in history.json()] == ["review_approved", "correct"]
    assert history.json()[1]["before_state"]["quantity_bricks"] == 2000
    assert history.json()[1]["after_state"]["quantity_bricks"] == 2500
    assert history.json()[1]["before_state"]["review_status"] == "approved"
    assert history.json()[1]["after_state"]["review_status"] == "pending"


def test_correction_rejects_unknown_fields_and_invalid_values() -> None:
    client, admin_token, employee_token = setup_review_client()
    submitted = client.post(
        "/api/v1/production",
        headers={"Authorization": f"Bearer {employee_token}"},
        json={
            "idempotency_key": str(uuid4()),
            "challan_number": "CORRECT-002",
            "production_date": "2026-12-31",
            "worker_name": "गणेश",
            "brick_size": "4_inch",
            "quantity_bricks": 2000,
            "cage_count": 4,
            "kiln_number": "भट्टी-१",
        },
    )
    submission_id = submitted.json()["id"]
    headers = {"Authorization": f"Bearer {admin_token}"}
    unknown = client.patch(
        f"/api/v1/admin/corrections/production/{submission_id}",
        headers=headers,
        json={"changes": {"created_by": str(uuid4())}, "reason": "चुकीची माहिती दुरुस्त करा"},
    )
    invalid = client.patch(
        f"/api/v1/admin/corrections/production/{submission_id}",
        headers=headers,
        json={"changes": {"quantity_bricks": -5}, "reason": "प्रमाण दुरुस्त करा"},
    )
    assert unknown.status_code == 422
    assert invalid.status_code == 422


def test_employee_cannot_correct_submission() -> None:
    client, _, employee_token = setup_review_client()
    response = client.patch(
        f"/api/v1/admin/corrections/production/{uuid4()}",
        headers={"Authorization": f"Bearer {employee_token}"},
        json={"changes": {"quantity_bricks": 100}, "reason": "नोंद दुरुस्त करा"},
    )
    assert response.status_code == 403
