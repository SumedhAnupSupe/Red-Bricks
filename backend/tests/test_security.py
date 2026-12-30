from uuid import uuid4
from app.core.security import create_access_token, create_refresh_token, decode_access_token, hash_password, hash_refresh_token, verify_password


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
