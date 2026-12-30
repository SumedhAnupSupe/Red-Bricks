from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker\nfrom sqlalchemy.pool import StaticPool

from app.core.security import hash_password
from app.db.base import Base
from app.db.session import get_db
from app.main import create_app
from app.models.identity import EmployeePermission, FormPermission, User


def build_client():
    engine = create_engine("sqlite+pysqlite:///:memory:", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    def override_db():
        with factory() as session:
            yield session

    app = create_app()
    app.dependency_overrides[get_db] = override_db
    with factory() as db:
        admin = User(username="admin", display_name="Admin", password_hash=hash_password("admin-test-password-123"), is_admin=True)
        employee = User(username="employee", display_name="Employee", password_hash=hash_password("employee-test-password-123"), permissions=[EmployeePermission(permission=FormPermission.PRODUCTION)])
        db.add_all([admin, employee])
        db.commit()
    return TestClient(app)


def test_login_me_and_refresh_rotation() -> None:
    client = build_client()
    login = client.post("/api/v1/auth/login", json={"username": "employee", "password": "employee-test-password-123"})
    assert login.status_code == 200
    first = login.json()
    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {first['access_token']}"})
    assert me.status_code == 200
    assert me.json()["permissions"] == ["production"]
    refreshed = client.post("/api/v1/auth/refresh", json={"refresh_token": first["refresh_token"]})
    assert refreshed.status_code == 200
    replay = client.post("/api/v1/auth/refresh", json={"refresh_token": first["refresh_token"]})
    assert replay.status_code == 401


def test_employee_cannot_manage_employees_but_admin_can() -> None:
    client = build_client()
    employee_token = client.post("/api/v1/auth/login", json={"username": "employee", "password": "employee-test-password-123"}).json()["access_token"]
    forbidden = client.get("/api/v1/admin/employees", headers={"Authorization": f"Bearer {employee_token}"})
    assert forbidden.status_code == 403
    admin_token = client.post("/api/v1/auth/login", json={"username": "admin", "password": "admin-test-password-123"}).json()["access_token"]
    created = client.post("/api/v1/admin/employees", headers={"Authorization": f"Bearer {admin_token}"}, json={"username": "new.worker", "display_name": "नवीन कामगार", "temporary_password": "temporary-password-123", "permissions": ["production", "sales"]})
    assert created.status_code == 201
    assert set(created.json()["permissions"]) == {"production", "sales"}


def test_deactivated_employee_cannot_login() -> None:
    client = build_client()
    admin_token = client.post("/api/v1/auth/login", json={"username": "admin", "password": "admin-test-password-123"}).json()["access_token"]
    employee_token = client.post("/api/v1/auth/login", json={"username": "employee", "password": "employee-test-password-123"}).json()["access_token"]
    employee = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {employee_token}"}).json()
    response = client.patch(f"/api/v1/admin/employees/{employee['id']}", headers={"Authorization": f"Bearer {admin_token}"}, json={"is_active": False})
    assert response.status_code == 200
    denied = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {employee_token}"})
    assert denied.status_code == 401
    login_denied = client.post("/api/v1/auth/login", json={"username": "employee", "password": "employee-test-password-123"})
    assert login_denied.status_code == 401


def test_admin_password_reset_revokes_existing_refresh_token() -> None:
    client = build_client()
    admin_token = client.post("/api/v1/auth/login", json={"username": "admin", "password": "admin-test-password-123"}).json()["access_token"]
    employee_login = client.post("/api/v1/auth/login", json={"username": "employee", "password": "employee-test-password-123"}).json()
    employee = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {employee_login['access_token']}"}).json()
    reset = client.post(f"/api/v1/admin/employees/{employee['id']}/reset-password", headers={"Authorization": f"Bearer {admin_token}"}, json={"temporary_password": "new-temporary-password-456"})
    assert reset.status_code == 204
    old_access = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {employee_login['access_token']}"})
    assert old_access.status_code == 401
    refresh = client.post("/api/v1/auth/refresh", json={"refresh_token": employee_login["refresh_token"]})
    assert refresh.status_code == 401
    old_password = client.post("/api/v1/auth/login", json={"username": "employee", "password": "employee-test-password-123"})
    assert old_password.status_code == 401
    new_password = client.post("/api/v1/auth/login", json={"username": "employee", "password": "new-temporary-password-456"})
    assert new_password.status_code == 200
