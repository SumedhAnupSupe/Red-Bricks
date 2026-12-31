from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from pydantic import SecretStr

from app.core.config import Settings
from app.db.base import Base
from app.db.session import get_db
from app.main import create_app
from app.api.routes import internal_sync


def setup_internal_sync_client(monkeypatch, secret: str | None):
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
    monkeypatch.setattr(
        internal_sync,
        "get_settings",
        lambda: Settings(
            google_spreadsheet_id="test-sheet" if secret else None,
            sync_worker_secret=SecretStr(secret) if secret else None,
        ),
    )
    monkeypatch.setattr(internal_sync, "build_adapter", lambda: object())
    return TestClient(app)


def test_internal_sync_endpoint_requires_worker_secret(monkeypatch) -> None:
    client = setup_internal_sync_client(monkeypatch, "a-long-test-worker-secret")
    denied = client.post("/api/v1/internal/sync/run")
    wrong = client.post(
        "/api/v1/internal/sync/run",
        headers={"Authorization": "Bearer wrong-secret"},
    )
    allowed = client.post(
        "/api/v1/internal/sync/run",
        headers={"Authorization": "Bearer a-long-test-worker-secret"},
    )
    assert denied.status_code == 401
    assert wrong.status_code == 401
    assert allowed.status_code == 200
    assert allowed.json() == {"processed": False, "reason": "no_pending_jobs"}


def test_internal_sync_endpoint_is_disabled_without_secret(monkeypatch) -> None:
    client = setup_internal_sync_client(monkeypatch, None)
    response = client.post("/api/v1/internal/sync/run")
    assert response.status_code == 503
