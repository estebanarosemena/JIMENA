from fastapi import APIRouter, Depends

from app.api.deps import get_auth_service, get_current_user, require_roles
from app.models import User
from app.schemas.user import LoginRequest, TokenResponse, UserCreate, UserRead
from app.services.auth_service import AuthService

router = APIRouter(tags=["auth"])


@router.post("/auth/login", response_model=TokenResponse)
def login(payload: LoginRequest, auth: AuthService = Depends(get_auth_service)):
    return TokenResponse(access_token=auth.login(payload.username, payload.password))


@router.get("/auth/me", response_model=UserRead)
def me(user: User = Depends(get_current_user)):
    return user


@router.post("/users", response_model=UserRead, status_code=201)
def create_user(
    payload: UserCreate,
    _: User = Depends(require_roles("admin")),
    auth: AuthService = Depends(get_auth_service),
):
    return auth.create_user(payload)
