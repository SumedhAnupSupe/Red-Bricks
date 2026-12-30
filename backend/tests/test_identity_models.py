from itertools import combinations

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.db.base import Base
from app.models.identity import EmployeePermission, FormPermission, User


def test_all_eight_employee_permission_combinations_are_supported() -> None:
    engine = create_engine("sqlite+pysqlite:///:memory:")
    Base.metadata.create_all(engine)
    permissions = list(FormPermission)
    combinations_to_test = [combo for size in range(4) for combo in combinations(permissions, size)]
    with Session(engine) as db:
        for index, combo in enumerate(combinations_to_test):
            db.add(User(
                username=f"worker{index}",
                display_name=f"कामगार {index}",
                password_hash=hash_password("temporary-password-123"),
                permissions=[EmployeePermission(permission=permission) for permission in combo],
            ))
        db.commit()
        employees = db.query(User).order_by(User.username).all()
        assert len(employees) == 8
        actual = [{item.permission for item in employee.permissions} for employee in employees]
        expected = [set(combo) for combo in combinations_to_test]
        assert actual == expected
