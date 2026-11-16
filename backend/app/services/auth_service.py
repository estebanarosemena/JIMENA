from functools import cache

from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)
from app.errors import AuthenticationError, DuplicateError
from app.models import User
from app.repositories import UserRepository
from app.schemas.user import UserCreate


@cache
def _dummy_hash() -> str:
    return hash_password("not-a-real-password")


class AuthService:
    def __init__(self, users: UserRepository) -> None:
        self.users = users

    def login(self, username: str, password: str) -> str:
        user = self.users.get_by_username(username)
        if user is None:
            # Verify against a dummy hash so that a wrong username and a wrong password
            # take the same time and cannot be told apart from the outside.
            verify_password(password, _dummy_hash())
            raise AuthenticationError("Incorrect username or password.")
        if not verify_password(password, user.password_hash):
            raise AuthenticationError("Incorrect username or password.")
        return create_access_token(user.id, user.role)

    def user_from_token(self, token: str) -> User:
        claims = decode_access_token(token)
        try:
            user_id = int(claims["sub"])
        except (KeyError, ValueError) as exc:
            raise AuthenticationError("Invalid authentication token.") from exc
        user = self.users.get(user_id)
        if user is None:
            raise AuthenticationError("The account of this token no longer exists.")
        return user

    def create_user(self, data: UserCreate) -> User:
        if self.users.get_by_username(data.username) is not None:
            raise DuplicateError("This username is already taken.")
        if self.users.get_by_email(data.email) is not None:
            raise DuplicateError("This email address is already registered.")
        user = User(
            username=data.username,
            email=data.email,
            password_hash=hash_password(data.password),
            role=data.role,
        )
        self.users.save(user)
        self.users.commit()
        return user
