from uuid import uuid4

from app.core.config import Settings
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_access_token,
    hash_password,
    hash_refresh_token,
    verify_password,
)


def test_local_dotenv_prevents_inherited_database_url_redirect(monkeypatch, tmp_path) -> None:
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".env").write_text(
        "APP_ENV=development\nDATABASE_URL=postgresql+psycopg://redbricks:local@localhost:5433/redbricks\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg2://other:secret@localhost:5433/sif_aegis")
    assert Settings().database_url == "postgresql+psycopg://redbricks:local@localhost:5433/redbricks"
    assert Settings(database_url="sqlite+pysqlite:///:memory:").database_url == "sqlite+pysqlite:///:memory:"


def test_process_environment_is_used_when_no_local_dotenv(monkeypatch, tmp_path) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://from-env@localhost:5433/other_db")
    assert Settings().database_url == "postgresql+psycopg://from-env@localhost:5433/other_db"


def test_password_hash_is_not_plaintext_and_verifies() -> None:
    digest = hash_password("correct-horse-battery-staple")
    assert digest != "correct-horse-battery-staple"
    assert verify_password("correct-horse-battery-staple", digest)
    assert not verify_password("incorrect-password", digest)


def test_access_token_round_trip() -> None:
    user_id = uuid4()
    token, expires_in = create_access_token(user_id)
    assert expires_in > 0
    assert decode_access_token(token) == (user_id, 0)


def test_refresh_token_is_random_and_only_hash_is_persisted() -> None:
    raw, digest = create_refresh_token()
    assert len(raw) > 40
    assert digest == hash_refresh_token(raw)
    assert raw != digest
