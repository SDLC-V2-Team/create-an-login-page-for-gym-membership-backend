"""Application configuration loaded from environment variables."""
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings for the Authentication Service."""

    # PostgreSQL connection (ADR-002)
    database_url: str = "postgresql+psycopg2://gym_user:gym_password@localhost:5432/gym_auth"

    # Session / JWT signing
    jwt_secret: str = "change-me-in-production"
    jwt_algorithm: str = "HS256"
    session_expire_minutes: int = 60

    # Bcrypt work factor (ADR-001 mandates minimum cost factor of 10)
    bcrypt_cost_factor: int = 12

    # CORS
    allowed_origins: str = "http://localhost:5173"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()
