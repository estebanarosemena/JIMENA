"""Password hashing and tokens (NFR-SEC-02)."""

import jwt
import pytest

from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)
from app.errors import AuthenticationError


def test_password_hash_is_salted_and_verifies():
    first, second = hash_password("s3cret-pass"), hash_password("s3cret-pass")
    assert first != second
    assert "s3cret-pass" not in first
    assert verify_password("s3cret-pass", first) and verify_password("s3cret-pass", second)


def test_wrong_password_does_not_verify():
    assert not verify_password("wrong", hash_password("s3cret-pass"))


def test_token_round_trip_returns_user_id():
    assert decode_access_token(create_access_token(42, "staff")) == 42


def test_tampered_and_expired_tokens_are_rejected():
    token = create_access_token(42, "staff")
    forged = jwt.encode({"sub": "1", "role": "admin"}, "another-key-of-sufficient-length-123")
    expired = create_access_token(42, "staff", minutes=-1)
    for bad in (token[:-2] + "xx", forged, expired):
        with pytest.raises(AuthenticationError):
            decode_access_token(bad)
