"""Domain errors.

This module has no dependencies on any other part of the application. Every layer
may import it: repositories raise these errors when the database rejects an
operation, services raise them when a business rule is broken, and the API layer
translates them into HTTP status codes (see `app/api/error_handlers.py`).
"""


class DomainError(Exception):
    """Base class for all errors that carry a message meant for the end user."""

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class NotFoundError(DomainError):
    """The requested record does not exist (HTTP 404)."""


class ValidationRuleError(DomainError):
    """A business rule was violated by otherwise well-formed input (HTTP 422)."""


class ConflictError(DomainError):
    """The operation conflicts with the current state of the data (HTTP 409)."""


class AppointmentConflictError(ConflictError):
    """The time interval overlaps another confirmed appointment (BR-04)."""


class DuplicateError(ConflictError):
    """A unique value (username, email, name) is already in use."""


class ReferenceInUseError(ConflictError):
    """The record is referenced by appointments and cannot be removed (BR-09)."""


class AuthenticationError(DomainError):
    """Missing, invalid or expired credentials (HTTP 401)."""


class PermissionDeniedError(DomainError):
    """The authenticated user lacks the required role (HTTP 403)."""
