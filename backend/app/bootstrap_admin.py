"""Create the first administrator from one-time server-side environment variables.

Run: python -m app.bootstrap_admin
Required: ADMIN_USERNAME, ADMIN_DISPLAY_NAME, ADMIN_PASSWORD, DATABASE_URL, JWT_SECRET.
The command refuses to create a second administrator and never prints the password.
"""
import os
import sys

from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.db.session import get_engine
from app.models import User


def main() -> int:
    username = os.environ.get("ADMIN_USERNAME", "").strip()
    display_name = os.environ.get("ADMIN_DISPLAY_NAME", "").strip()
    password = os.environ.get("ADMIN_PASSWORD", "")
    if not username or not display_name or len(password) < 16:
        print("Set ADMIN_USERNAME, ADMIN_DISPLAY_NAME and ADMIN_PASSWORD (at least 16 characters).", file=sys.stderr)
        return 2

    with Session(get_engine()) as db:
        if db.query(User).filter(User.is_admin.is_(True)).first() is not None:
            print("An administrator already exists; bootstrap refused.", file=sys.stderr)
            return 3
        if db.query(User).filter(User.username == username).first() is not None:
            print("The requested username already exists; bootstrap refused.", file=sys.stderr)
            return 4
        db.add(User(username=username, display_name=display_name, password_hash=hash_password(password), is_admin=True, is_active=True))
        db.commit()
    print("Initial administrator created.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
