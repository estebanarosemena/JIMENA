"""Creates the first administrator if the users table is empty.

Run with: python -m app.bootstrap
It reads FIRST_ADMIN_USERNAME, FIRST_ADMIN_EMAIL and FIRST_ADMIN_PASSWORD.
"""

from app.core.config import get_settings
from app.core.database import get_session_factory
from app.repositories.user import UserRepository
from app.schemas.user import UserCreate
from app.services.auth_service import AuthService


def create_first_admin() -> str:
    """Create the administrator and return a message describing what happened."""
    settings = get_settings()
    with get_session_factory()() as session:
        users = UserRepository(session)
        if users.count() > 0:
            return "Users already exist; nothing to do."
        if not (
            settings.first_admin_username
            and settings.first_admin_email
            and settings.first_admin_password
        ):
            return "FIRST_ADMIN_* variables are not set; no administrator created."
        AuthService(users).create_user(
            UserCreate(
                username=settings.first_admin_username,
                email=settings.first_admin_email,
                password=settings.first_admin_password,
                role="admin",
            )
        )
        return f"Administrator '{settings.first_admin_username}' created."


if __name__ == "__main__":
    print(create_first_admin())
