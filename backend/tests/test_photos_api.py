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
from app.api.routes.photos import get_drive_storage


class FakeDriveStorage:
    def __init__(self) -> None:
        self.calls: list[dict] = []

    def upload(
        self, *, content: bytes, mime_type: str, filename: str, idempotency_key: str
    ) -> dict:
        self.calls.append({
            "content": content,
            "mime_type": mime_type,
            "filename": filename,
            "idempotency_key": idempotency_key,
        })
        return {"id": f"drive-file-{len(self.calls)}"}

    def download(self, file_id: str) -> bytes:
        return bytes([0xff, 0xd8, 0xff]) + b"synthetic-test-photo"


def setup_photo_client() -> tuple[TestClient, str, str, FakeDriveStorage]:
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

    storage = FakeDriveStorage()
    app = create_app()
    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_drive_storage] = lambda: storage
    with factory() as db:
        production = User(
            username="photo-production",
            display_name="Production",
            password_hash=hash_password("photo-production-password-123"),
            permissions=[EmployeePermission(permission=FormPermission.PRODUCTION)],
        )
        sales = User(
            username="photo-sales",
            display_name="Sales",
            password_hash=hash_password("photo-sales-password-123"),
            permissions=[EmployeePermission(permission=FormPermission.SALES)],
        )
        db.add_all([production, sales])
        db.commit()

    def login(username: str, password: str) -> str:
        response = TestClient(app).post(
            "/api/v1/auth/login", json={"username": username, "password": password}
        )
        assert response.status_code == 200
        return response.json()["access_token"]

    return (
        TestClient(app),
        login("photo-production", "photo-production-password-123"),
        login("photo-sales", "photo-sales-password-123"),
        storage,
    )


def test_photo_upload_is_idempotent_and_can_be_attached_to_production() -> None:
    client, production_token, _, storage = setup_photo_client()
    key = str(uuid4())
    headers = {"Authorization": f"Bearer {production_token}"}
    file_bytes = b"\xff\xd8\xff" + b"synthetic-test-photo"
    first = client.post(
        "/api/v1/photos",
        headers=headers,
        data={"submission_type": "production", "idempotency_key": key},
        files={"file": ("test.jpg", file_bytes, "image/jpeg")},
    )
    retry = client.post(
        "/api/v1/photos",
        headers=headers,
        data={"submission_type": "production", "idempotency_key": key},
        files={"file": ("test.jpg", file_bytes, "image/jpeg")},
    )
    assert first.status_code == 201
    assert retry.status_code == 200
    assert retry.json()["id"] == first.json()["id"]
    assert len(storage.calls) == 1
    assert storage.calls[0]["idempotency_key"].endswith(f":production:{key}")

    submitted = client.post(
        "/api/v1/production",
        headers=headers,
        json={
            "idempotency_key": key,
            "challan_number": "PHOTO-001",
            "production_date": "2026-12-31",
            "worker_name": "गणेश",
            "brick_size": "4_inch",
            "quantity_bricks": 2000,
            "cage_count": 4,
            "kiln_number": "भट्टी-१",
            "photo_id": first.json()["id"],
        },
    )
    assert submitted.status_code == 201
    assert submitted.json()["photo_id"] == first.json()["id"]


def test_photo_upload_rejects_wrong_permission_and_mismatched_content() -> None:
    client, production_token, sales_token, storage = setup_photo_client()
    file_bytes = b"\xff\xd8\xff" + b"synthetic-test-photo"
    forbidden = client.post(
        "/api/v1/photos",
        headers={"Authorization": f"Bearer {sales_token}"},
        data={"submission_type": "production", "idempotency_key": str(uuid4())},
        files={"file": ("test.jpg", file_bytes, "image/jpeg")},
    )
    invalid = client.post(
        "/api/v1/photos",
        headers={"Authorization": f"Bearer {production_token}"},
        data={"submission_type": "production", "idempotency_key": str(uuid4())},
        files={"file": ("fake.png", b"not-a-png", "image/png")},
    )
    assert forbidden.status_code == 403
    assert invalid.status_code == 415
    assert storage.calls == []


def test_photo_content_is_available_only_to_owner_or_admin() -> None:
    client, production_token, sales_token, _ = setup_photo_client()
    upload = client.post(
        "/api/v1/photos",
        headers={"Authorization": f"Bearer {production_token}"},
        data={"submission_type": "production", "idempotency_key": str(uuid4())},
        files={"file": ("test.jpg", bytes([0xff, 0xd8, 0xff]) + b"synthetic-test-photo", "image/jpeg")},
    )
    assert upload.status_code == 201
    photo_id = upload.json()["id"]

    owner = client.get(
        f"/api/v1/photos/{photo_id}/content",
        headers={"Authorization": f"Bearer {production_token}"},
    )
    denied = client.get(
        f"/api/v1/photos/{photo_id}/content",
        headers={"Authorization": f"Bearer {sales_token}"},
    )
    assert owner.status_code == 200
    assert owner.headers["content-type"] == "image/jpeg"
    assert owner.content.startswith(bytes([0xff, 0xd8, 0xff]))
    assert denied.status_code == 403
