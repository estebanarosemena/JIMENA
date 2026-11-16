import jwt
import pytest

from app.core.config import get_settings
from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)
from app.errors import AuthenticationError


def test_password_is_hashed_not_stored_in_plain_text():
    hashed = hash_password("correct horse battery")
    assert "correct horse" not in hashed
    assert hashed.startswith("$2")
    assert verify_password("correct horse battery", hashed)
    assert not verify_password("wrong password", hashed)


def test_same_password_produces_different_hashes():
    assert hash_password("same-password") != hash_password("same-password")


def test_token_round_trip():
    claims = decode_access_token(create_access_token(7, "admin"))
    assert claims["sub"] == "7" and claims["role"] == "admin"


def test_tampered_or_expired_token_is_rejected():
    with pytest.raises(AuthenticationError):
        decode_access_token(create_access_token(7, "admin") + "x")
    expired = jwt.encode({"sub": "7", "exp": 1}, get_settings().secret_key, algorithm="HS256")
    with pytest.raises(AuthenticationError):
        decode_access_token(expired)
