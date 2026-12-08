"""User administration, for administrators only (FR-12)."""

from fastapi import APIRouter, Depends

from app.api.deps import admin_only, get_auth_service
from app.schemas.user import UserCreate, UserRead
from app.services.auth_service import AuthService

router = APIRouter(prefix="/api/users", tags=["users"], dependencies=[admin_only])


@router.get("", response_model=list[UserRead])
def list_users(auth: AuthService = Depends(get_auth_service)):
    """Every account."""
    return auth.list_users()


@router.post("", response_model=UserRead, status_code=201)
def create_user(payload: UserCreate, auth: AuthService = Depends(get_auth_service)):
    """Create an account with role admin or staff."""
    return auth.create_user(payload)
