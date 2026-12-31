from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.security import hash_password
from app.db.base import Base
from app.db.session import get_db
from app.main import create_app
from app.models.identity import User
from app.models.outbox import SpreadsheetOutbox, SyncStatus
from app.models.review import AdminAuditLog


def setup_reconciliation_client():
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
            username="sync-admin",
            display_name="Sync Admin",
            password_hash=hash_password("sync-admin-password-123"),
            is_admin=True,
        )
        job = SpreadsheetOutbox(
            submission_type="production",
            submission_id=uuid4(),
            idempotency_key=uuid4(),
            status=SyncStatus.MANUAL_REVIEW,
            last_error="Remote append outcome uncertain",
        )
        db.add_all([admin, job])
        db.commit()
        job_id = job.id

    client = TestClient(app)
    login = client.post(
        "/api/v1/auth/login",
        json={"username": "sync-admin", "password": "sync-admin-password-123"},
    )
    assert login.status_code == 200
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    return client, factory, job_id, headers


def test_admin_can_mark_manual_sync_as_synced_with_range_and_reason() -> None:
    client, factory, job_id, headers = setup_reconciliation_client()
    response = client.post(
        f"/api/v1/admin/sync-jobs/{job_id}/resolve",
        headers=headers,
        json={
            "action": "mark_synced",
            "reason": "शीटमध्ये नोंद तपासून पुष्टी केली.",
            "spreadsheet_row": "'तयार मालाचे उत्पादन'!A12:K12",
        },
    )
    assert response.status_code == 200
    assert response.json()["status"] == "synced"
    assert response.json()["spreadsheet_row"] == "'तयार मालाचे उत्पादन'!A12:K12"
    with factory() as db:
        audit = db.query(AdminAuditLog).filter(AdminAuditLog.submission_id == job_id).one()
        assert audit.action == "sync_marked_synced"
        assert audit.before_state["status"] == "manual_review"
        assert audit.after_state["status"] == "synced"


def test_admin_can_retry_only_after_confirming_no_remote_row() -> None:
    client, factory, job_id, headers = setup_reconciliation_client()
    response = client.post(
        f"/api/v1/admin/sync-jobs/{job_id}/resolve",
        headers=headers,
        json={
            "action": "retry",
            "reason": "शीट तपासली; नोंद अस्तित्वात नाही.",
            "verified_no_remote_row": True,
        },
    )
    assert response.status_code == 200
    assert response.json()["status"] == "pending"
    assert response.json()["spreadsheet_row"] is None
    with factory() as db:
        audit = db.query(AdminAuditLog).filter(AdminAuditLog.submission_id == job_id).one()
        assert audit.action == "sync_retry_authorized"


def test_manual_sync_retry_requires_explicit_remote_absence_confirmation() -> None:
    client, _, job_id, headers = setup_reconciliation_client()
    response = client.post(
        f"/api/v1/admin/sync-jobs/{job_id}/resolve",
        headers=headers,
        json={"action": "retry", "reason": "तपासणी केली."},
    )
    assert response.status_code == 422
