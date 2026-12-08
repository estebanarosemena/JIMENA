"""Authentication and user accounts (FR-01, FR-12)."""

from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)
from app.errors import AuthenticationError
from app.models import User
from app.repositories.user import UserRepository
from app.schemas.user import UserCreate


class AuthService:
    """Logs users in, resolves tokens and creates accounts."""

    def __init__(self, users: UserRepository) -> None:
        self.users = users

    def login(self, username: str, password: str) -> str:
        """Return an access token, or raise AuthenticationError.

        The same message is used for an unknown user and a wrong password, so the
        response does not reveal which usernames exist.
        """
        user = self.users.get_by_username(username)
        if user is None or not verify_password(password, user.password_hash):
            raise AuthenticationError("Incorrect username or password.")
        return create_access_token(user.id, user.role)

    def user_from_token(self, token: str) -> User:
        """Return the account identified by a valid token."""
        user = self.users.get(decode_access_token(token))
        if user is None:
            raise AuthenticationError("Invalid or expired token.")
        return user

    def create_user(self, data: UserCreate) -> User:
        """Create an account. The password is stored only as a bcrypt hash."""
        user = User(
            username=data.username,
            email=data.email,
            password_hash=hash_password(data.password),
            role=data.role,
        )
        self.users.save(user)
        self.users.commit()
        return user

    def list_users(self) -> list[User]:
        """Every account, ordered by id."""
        return self.users.list()
