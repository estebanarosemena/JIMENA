"""Domain exceptions shared by every layer.

This module depends on nothing, so repositories, services and the API can all
import it. Each exception describes what went wrong in business terms; the API
layer decides which HTTP status code it becomes (api/error_handlers.py).
"""


class DomainError(Exception):
    """Base class of every error that the application reports to the user."""

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class NotFoundError(DomainError):
    """A referenced record does not exist (BR-01, BR-02)."""


class AppointmentConflictError(DomainError):
    """The requested interval overlaps another confirmed appointment (BR-04)."""


class ValidationRuleError(DomainError):
    """The request is well formed but breaks a business rule."""


class DuplicateError(DomainError):
    """A value that must be unique is already in use."""


class ReferenceInUseError(DomainError):
    """The record cannot be deleted because other records point to it (BR-09)."""


class AuthenticationError(DomainError):
    """Missing, invalid or expired credentials."""


class PermissionDeniedError(DomainError):
    """The user is authenticated but their role does not allow the action."""
