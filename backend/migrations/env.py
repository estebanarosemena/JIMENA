"""Alembic environment: the database URL comes from DATABASE_URL, never from alembic.ini."""

from alembic import context
from sqlalchemy import create_engine

from app.core.config import get_settings
from app.models import Base

target_metadata = Base.metadata


def run_migrations_online() -> None:
    """Apply migrations on a live connection."""
    engine = create_engine(
        get_settings().database_url, connect_args={"options": "-c timezone=UTC"}
    )
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()
    engine.dispose()


run_migrations_online()
