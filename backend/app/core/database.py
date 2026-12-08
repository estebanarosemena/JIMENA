"""Database engine and per-request session.

Every connection is opened with the session time zone set to UTC, so that the
database never converts instants to a local zone (BR-10).
"""

from collections.abc import Iterator
from functools import lru_cache

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings


@lru_cache
def get_engine() -> Engine:
    """Create the engine once per process."""
    return create_engine(
        get_settings().database_url,
        pool_pre_ping=True,
        connect_args={"options": "-c timezone=UTC"},
    )


# sessionmaker is generic since SQLAlchemy 2.0; pylint cannot infer that (false positive).
@lru_cache
def get_session_factory() -> sessionmaker[Session]:  # pylint: disable=unsubscriptable-object
    """Return the factory that creates sessions bound to the engine."""
    return sessionmaker(bind=get_engine(), autoflush=False, expire_on_commit=False)


def get_db() -> Iterator[Session]:
    """Yield one session per request and always close it afterwards."""
    session = get_session_factory()()
    try:
        yield session
    finally:
        session.close()
