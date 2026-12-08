"""Login and current user (FR-01)."""

from fastapi import APIRouter, Depends

from app.api.deps import get_auth_service, get_current_user
from app.models import User
from app.schemas.user import LoginRequest, Token, UserRead
from app.services.auth_service import AuthService

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/login", response_model=Token)
def login(payload: LoginRequest, auth: AuthService = Depends(get_auth_service)):
    """Exchange a username and password for an access token."""
    return Token(access_token=auth.login(payload.username, payload.password))


@router.get("/me", response_model=UserRead)
def me(user: User = Depends(get_current_user)):
    """The account of the token holder."""
    return user
