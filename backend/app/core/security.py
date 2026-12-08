"""Password hashing (bcrypt) and access tokens (JWT, HS256) - NFR-SEC-02."""

from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from app.core.config import get_settings
from app.errors import AuthenticationError

ALGORITHM = "HS256"


def hash_password(password: str) -> str:
    """Hash a password with a random salt. The password itself is never stored."""
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    """Check a password against a stored bcrypt hash."""
    return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))


def create_access_token(user_id: int, role: str, minutes: int | None = None) -> str:
    """Create a signed token that identifies the user and expires."""
    settings = get_settings()
    lifetime = minutes if minutes is not None else settings.access_token_minutes
    payload = {
        "sub": str(user_id),
        "role": role,
        "exp": datetime.now(timezone.utc) + timedelta(minutes=lifetime),
    }
    return jwt.encode(payload, settings.secret_key, algorithm=ALGORITHM)


def decode_access_token(token: str) -> int:
    """Return the user id stored in a valid token, or raise AuthenticationError."""
    try:
        payload = jwt.decode(token, get_settings().secret_key, algorithms=[ALGORITHM])
        return int(payload["sub"])
    except (jwt.InvalidTokenError, KeyError, ValueError) as exc:
        raise AuthenticationError("Invalid or expired token.") from exc
