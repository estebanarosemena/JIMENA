"""Database engine and request-scoped session."""

from collections.abc import Iterator
from functools import lru_cache

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings


@lru_cache
def get_engine() -> Engine:
    # BR-10: every connection works in UTC, so timestamps always come back in UTC
    # whatever time zone the database server happens to be configured with.
    return create_engine(
        get_settings().database_url,
        pool_pre_ping=True,
        connect_args={"options": "-c timezone=UTC"},
    )


@lru_cache
def get_sessionmaker() -> sessionmaker[Session]:
    return sessionmaker(bind=get_engine())


def get_db() -> Iterator[Session]:
    """FastAPI dependency: one session per request, always closed afterwards.

    Transactions are committed explicitly by the service layer (through its
    repositories). If a request fails before committing, closing the session
    rolls the transaction back.
    """
    session = get_sessionmaker()()
    try:
        yield session
    finally:
        session.close()
