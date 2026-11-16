"""Application settings, read from environment variables (and an optional .env file).

No credential is hard-coded: `DATABASE_URL` and `SECRET_KEY` are mandatory, so
the application refuses to start if they are missing (see `.env.example`).
"""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str
    secret_key: str
    access_token_expire_minutes: int = 60
    bcrypt_rounds: int = 12
    # Appointments are stored in UTC (BR-10). This zone is only used by clients to
    # display local times and is exposed here so it is documented in one place.
    business_timezone: str = "Europe/Madrid"
    cors_origins: list[str] = ["http://localhost:5173"]

    # Optional first administrator, created at start-up when the users table is empty.
    bootstrap_admin_username: str | None = None
    bootstrap_admin_email: str | None = None
    bootstrap_admin_password: str | None = None


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]
