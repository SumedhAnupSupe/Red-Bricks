from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from app.core.security import hash_password
from app.db.base import Base
from app.models.identity import EmployeePermission, FormPermission, User


def test_employee_can_have_multiple_form_permissions() -> None:
    engine = create_engine("sqlite+pysqlite:///:memory:")
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        employee = User(username="worker01", display_name="कामगार", password_hash=hash_password("long-temporary-password"), permissions=[EmployeePermission(permission=FormPermission.PRODUCTION), EmployeePermission(permission=FormPermission.SALES)])
        db.add(employee)
        db.commit()
        db.refresh(employee)
        assert {item.permission for item in employee.permissions} == {FormPermission.PRODUCTION, FormPermission.SALES}
