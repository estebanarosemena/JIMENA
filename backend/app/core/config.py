"""Application settings, read from environment variables (or a local .env file).

DATABASE_URL and SECRET_KEY have no default: the application refuses to start
without them, so no secret is ever written in the code (AD 4.10).
"""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Every setting the application reads. See .env.example."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str
    secret_key: str
    access_token_minutes: int = 60
    cors_origins: str = "http://localhost:5173"

    first_admin_username: str | None = None
    first_admin_email: str | None = None
    first_admin_password: str | None = None


@lru_cache
def get_settings() -> Settings:
    """Return the settings, created once per process."""
    return Settings()
