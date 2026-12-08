"""Common operations of every repository, and translation of database errors."""

from typing import Generic, TypeVar

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.errors import (
    AppointmentConflictError,
    DomainError,
    DuplicateError,
    ReferenceInUseError,
    ValidationRuleError,
)

ModelT = TypeVar("ModelT")

# PostgreSQL SQLSTATE codes of the constraint violations we translate.
UNIQUE_VIOLATION = "23505"
FOREIGN_KEY_VIOLATION = "23503"
EXCLUSION_VIOLATION = "23P01"
CHECK_VIOLATION = "23514"


class BaseRepository(Generic[ModelT]):
    """Reads and writes rows of one table. Subclasses set `model`."""

    model: type[ModelT]

    def __init__(self, session: Session) -> None:
        self.session = session

    def get(self, record_id: int) -> ModelT | None:
        """Return the row with this primary key, or None."""
        return self.session.get(self.model, record_id)

    def list(self, offset: int = 0, limit: int = 100) -> list[ModelT]:
        """Return rows ordered by id."""
        stmt = select(self.model).order_by(self.model.id).offset(offset).limit(limit)
        return list(self.session.scalars(stmt))

    def save(self, record: ModelT) -> ModelT:
        """Insert or update a row and send it to the database."""
        self.session.add(record)
        self._flush()
        return record

    def delete(self, record: ModelT) -> None:
        """Delete a row."""
        self.session.delete(record)
        self._flush()

    def commit(self) -> None:
        """Make the changes of the current transaction permanent."""
        self.session.commit()

    def rollback(self) -> None:
        """Undo the changes of the current transaction."""
        self.session.rollback()

    def _flush(self) -> None:
        try:
            self.session.flush()
        except IntegrityError as exc:
            self.session.rollback()
            raise _translate(exc) from exc


def _translate(exc: IntegrityError) -> DomainError | IntegrityError:
    sqlstate = getattr(exc.orig, "sqlstate", None)
    if sqlstate == EXCLUSION_VIOLATION:
        return AppointmentConflictError(
            "The selected time overlaps another confirmed appointment."
        )
    if sqlstate == UNIQUE_VIOLATION:
        return DuplicateError("A record with the same unique value already exists.")
    if sqlstate == FOREIGN_KEY_VIOLATION:
        return ReferenceInUseError("The record is still referenced by other records.")
    if sqlstate == CHECK_VIOLATION:
        return ValidationRuleError("The data breaks a rule of the database schema.")
    return exc
