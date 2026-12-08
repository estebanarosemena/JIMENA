"""Single place where domain errors become HTTP status codes."""

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.errors import (
    AppointmentConflictError,
    AuthenticationError,
    DomainError,
    DuplicateError,
    NotFoundError,
    PermissionDeniedError,
    ReferenceInUseError,
    ValidationRuleError,
)

STATUS_BY_ERROR: dict[type[DomainError], int] = {
    NotFoundError: 404,
    AppointmentConflictError: 409,
    DuplicateError: 409,
    ReferenceInUseError: 409,
    ValidationRuleError: 422,
    AuthenticationError: 401,
    PermissionDeniedError: 403,
}


def status_for(error: DomainError) -> int:
    """HTTP status code of a domain error (400 for an unmapped one)."""
    for error_type, status in STATUS_BY_ERROR.items():
        if isinstance(error, error_type):
            return status
    return 400


async def domain_error_handler(_request: Request, exc: Exception) -> JSONResponse:
    """Turn a DomainError into a JSON response with a readable message."""
    assert isinstance(exc, DomainError)
    headers = {"WWW-Authenticate": "Bearer"} if isinstance(exc, AuthenticationError) else None
    return JSONResponse(
        status_code=status_for(exc), content={"detail": exc.message}, headers=headers
    )


def register_error_handlers(app: FastAPI) -> None:
    """Attach the handler to the application."""
    app.add_exception_handler(DomainError, domain_error_handler)
