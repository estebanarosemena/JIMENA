"""Creates the first administrator when the users table is empty."""

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.repositories import UserRepository
from app.schemas.user import UserCreate
from app.services.auth_service import AuthService


def bootstrap_admin(session: Session, settings: Settings) -> bool:
    if not (
        settings.bootstrap_admin_username
        and settings.bootstrap_admin_email
        and settings.bootstrap_admin_password
    ):
        return False
    users = UserRepository(session)
    if users.count() > 0:
        return False
    AuthService(users).create_user(
        UserCreate(
            username=settings.bootstrap_admin_username,
            email=settings.bootstrap_admin_email,
            password=settings.bootstrap_admin_password,
            role="admin",
        )
    )
    return True
