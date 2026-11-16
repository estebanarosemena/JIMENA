"""Generic repository: the only place where SQLAlchemy sessions are used for writes.

Every concrete repository inherits the basic operations and adds the queries that are
specific to its table. Services never see a `Session`: they call repository methods.
"""

from typing import Generic, TypeVar

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.errors import AppointmentConflictError, DomainError, DuplicateError, ReferenceInUseError
from app.models.base import Base

ModelT = TypeVar("ModelT", bound=Base)

# PostgreSQL SQLSTATE codes for the constraint violations the application understands.
EXCLUSION_VIOLATION = "23P01"
UNIQUE_VIOLATION = "23505"
FOREIGN_KEY_VIOLATION = "23503"


class BaseRepository(Generic[ModelT]):
    model: type[ModelT]

    def __init__(self, session: Session) -> None:
        self.session = session

    def get(self, record_id: int) -> ModelT | None:
        return self.session.get(self.model, record_id)

    def save(self, record: ModelT) -> ModelT:
        """Insert or update `record` and send it to the database immediately, so that
        constraint violations surface here as domain errors, not later at commit."""
        self.session.add(record)
        self._flush()
        return record

    def delete(self, record: ModelT) -> None:
        self.session.delete(record)
        self._flush()

    def commit(self) -> None:
        self.session.commit()

    def rollback(self) -> None:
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
    return exc
