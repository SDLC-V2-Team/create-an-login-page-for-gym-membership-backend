"""Tests for auth-service/app/config.py — Settings and get_settings."""
import importlib
import sys
import os

import pytest


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _fresh_settings(**env_overrides):
    """
    Create a fresh Settings instance with optional environment overrides.
    We patch os.environ so pydantic-settings picks the values up,
    then restore the original environment afterwards.
    """
    original = os.environ.copy()
    try:
        os.environ.update({k.upper(): str(v) for k, v in env_overrides.items()})
        # Re-import to get a module-level fresh class without the lru_cache
        # We import the module directly each time to avoid cache contamination.
        if "app.config" in sys.modules:
            del sys.modules["app.config"]
        # Adjust path so the auth-service package is importable
        auth_service_path = os.path.join(os.path.dirname(__file__), "..", "auth-service")
        auth_service_path = os.path.abspath(auth_service_path)
        if auth_service_path not in sys.path:
            sys.path.insert(0, auth_service_path)
        from app.config import Settings  # noqa: PLC0415
        return Settings()
    finally:
        os.environ.clear()
        os.environ.update(original)


@pytest.fixture(autouse=True)
def _ensure_path():
    """Ensure auth-service is on sys.path for every test."""
    auth_service_path = os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", "auth-service")
    )
    if auth_service_path not in sys.path:
        sys.path.insert(0, auth_service_path)
    yield


@pytest.fixture()
def fresh_get_settings():
    """
    Return a get_settings callable with a cleared lru_cache so each test
    starts from a known state.
    """
    # Remove cached module so we get a new lru_cache instance
    for key in list(sys.modules.keys()):
        if "app.config" in key:
            del sys.modules[key]
    from app.config import get_settings  # noqa: PLC0415
    get_settings.cache_clear()
    yield get_settings
    get_settings.cache_clear()


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

class TestSettingsDefaults:
    """Happy-path: verify hard-coded defaults are applied when no env vars set."""

    def test_default_database_url(self):
        settings = _fresh_settings()
        assert settings.database_url == (
            "postgresql+psycopg2://gym_user:gym_password@localhost:5432/gym_auth"
        )

    def test_default_jwt_values(self):
        settings = _fresh_settings()
        assert settings.jwt_secret == "change-me-in-production"
        assert settings.jwt_algorithm == "HS256"
        assert settings.session_expire_minutes == 60

    def test_default_bcrypt_cost_factor_meets_minimum(self):
        """ADR-001 mandates minimum cost factor of 10; default must be >= 10."""
        settings = _fresh_settings()
        assert settings.bcrypt_cost_factor >= 10
        assert settings.bcrypt_cost_factor == 12

    def test_default_allowed_origins(self):
        settings = _fresh_settings()
        assert settings.allowed_origins == "http://localhost:5173"


class TestSettingsEnvOverrides:
    """Verify that environment variables correctly override defaults."""

    def test_override_database_url(self):
        custom_url = "postgresql+psycopg2://admin:secret@db-host:5432/production_db"
        settings = _fresh_settings(database_url=custom_url)
        assert settings.database_url == custom_url

    def test_override_jwt_secret(self):
        settings = _fresh_settings(jwt_secret="super-secret-key-for-tests")
        assert settings.jwt_secret == "super-secret-key-for-tests"

    def test_override_bcrypt_cost_factor(self):
        settings = _fresh_settings(bcrypt_cost_factor=14)
        assert settings.bcrypt_cost_factor == 14

    def test_override_session_expire_minutes(self):
        settings = _fresh_settings(session_expire_minutes=30)
        assert settings.session_expire_minutes == 30


class TestGetSettings:
    """Tests for the get_settings cached factory."""

    def test_get_settings_returns_settings_instance(self, fresh_get_settings):
        from app.config import Settings  # noqa: PLC0415
        result = fresh_get_settings()
        assert isinstance(result, Settings)

    def test_get_settings_is_cached(self, fresh_get_settings):
        """Calling get_settings twice must return the exact same object (lru_cache)."""
        first = fresh_get_settings()
        second = fresh_get_settings()
        assert first is second

    def test_get_settings_has_valid_defaults(self, fresh_get_settings):
        """Settings returned by get_settings should carry the expected default JWT algo."""
        result = fresh_get_settings()
        assert result.jwt_algorithm == "HS256"