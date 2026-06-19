"""Tests for auth-service/app/main.py – register, login, me endpoints."""
import types
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient


# ---------------------------------------------------------------------------
# Minimal stubs so we can import app.main without a real DB / config
# ---------------------------------------------------------------------------

def _make_settings():
    s = MagicMock()
    s.allowed_origins = "http://localhost:3000"
    return s


# Patch heavy dependencies before importing the module under test
@pytest.fixture(scope="session", autouse=True)
def _patch_imports():
    fake_settings = _make_settings()

    fake_user_model = MagicMock()
    fake_user_model.username = "johndoe"
    fake_user_model.email = "john@example.com"
    fake_user_model.id = 1

    with (
        patch("app.config.get_settings", return_value=fake_settings),
        patch("app.database.init_db"),
        patch("app.database.get_db"),
    ):
        yield


# ---------------------------------------------------------------------------
# We import the app AFTER patching so lifespan / settings resolve correctly
# ---------------------------------------------------------------------------

@pytest.fixture(scope="session")
def client():
    # Re-patch everything needed at import time
    fake_settings = _make_settings()

    with (
        patch("app.config.get_settings", return_value=fake_settings),
        patch("app.database.init_db"),
    ):
        from app.main import app  # noqa: PLC0415
        with TestClient(app, raise_server_exceptions=True) as c:
            yield c


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_db_user(username="johndoe", email="john@example.com", hashed_password="hashed"):
    user = MagicMock()
    user.username = username
    user.email = email
    user.hashed_password = hashed_password
    user.id = 1
    user.is_active = True
    return user


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

class TestHealthCheck:
    def test_health_returns_ok(self, client):
        """Happy path – /health liveness probe returns status ok."""
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json() == {"status": "ok"}


class TestRegister:
    def test_register_new_user_returns_201(self, client):
        """Happy path – registering a brand-new user returns 201 with user data."""
        db_user = _make_db_user()

        with (
            patch("app.main.crud.get_user_by_username", return_value=None),
            patch("app.main.crud.get_user_by_email", return_value=None),
            patch("app.main.crud.create_user", return_value=db_user),
            patch(
                "app.main.UserPublic.model_validate",
                return_value=MagicMock(
                    model_dump=lambda: {"id": 1, "username": "johndoe", "email": "john@example.com"}
                ),
            ),
        ):
            payload = {
                "username": "johndoe",
                "email": "john@example.com",
                "password": "StrongPass1!",
            }
            response = client.post("/api/auth/register", json=payload)

        assert response.status_code == 201

    def test_register_duplicate_username_returns_409(self, client):
        """Error path – duplicate username triggers 409 Conflict."""
        db_user = _make_db_user()

        with patch("app.main.crud.get_user_by_username", return_value=db_user):
            payload = {
                "username": "johndoe",
                "email": "other@example.com",
                "password": "StrongPass1!",
            }
            response = client.post("/api/auth/register", json=payload)

        assert response.status_code == 409
        assert "already taken" in response.text.lower() or "conflict" in response.text.lower()

    def test_register_duplicate_email_returns_409(self, client):
        """Error path – duplicate email triggers 409 Conflict."""
        db_user = _make_db_user()

        with (
            patch("app.main.crud.get_user_by_username", return_value=None),
            patch("app.main.crud.get_user_by_email", return_value=db_user),
        ):
            payload = {
                "username": "newuser",
                "email": "john@example.com",
                "password": "StrongPass1!",
            }
            response = client.post("/api/auth/register", json=payload)

        assert response.status_code == 409


class TestLogin:
    def test_login_valid_credentials_returns_token(self, client):
        """Happy path – correct credentials return access token."""
        db_user = _make_db_user()

        with (
            patch("app.main.crud.get_user_by_username", return_value=db_user),
            patch("app.main.verify_password", return_value=True),
            patch("app.main.create_access_token", return_value=("fake.jwt.token", 3600)),
            patch(
                "app.main.UserPublic.model_validate",
                return_value=MagicMock(
                    username="johndoe",
                    email="john@example.com",
                    id=1,
                ),
            ),
        ):
            response = client.post(
                "/api/auth/login",
                json={"username": "johndoe", "password": "StrongPass1!"},
            )

        assert response.status_code == 200
        body = response.json()
        assert "access_token" in body
        assert body["access_token"] == "fake.jwt.token"
        assert body["expires_in"] == 3600

    def test_login_invalid_password_returns_401(self, client):
        """Error path – wrong password returns 401 Unauthorized."""
        db_user = _make_db_user()

        with (
            patch("app.main.crud.get_user_by_username", return_value=db_user),
            patch("app.main.verify_password", return_value=False),
        ):
            response = client.post(
                "/api/auth/login",
                json={"username": "johndoe", "password": "WrongPassword"},
            )

        assert response.status_code == 401
        assert "invalid" in response.text.lower()

    def test_login_unknown_user_returns_401(self, client):
        """Edge case – non-existent user should not leak information (401)."""
        with patch("app.main.crud.get_user_by_username", return_value=None):
            response = client.post(
                "/api/auth/login",
                json={"username": "ghost", "password": "anything"},
            )

        assert response.status_code == 401


class TestMe:
    def test_me_with_valid_token_returns_user(self, client):
        """Happy path – valid bearer token returns authenticated user profile."""
        db_user = _make_db_user()

        with (
            patch("app.main.decode_access_token", return_value="johndoe"),
            patch("app.main.crud.get_user_by_username", return_value=db_user),
            patch(
                "app.main.UserPublic.model_validate",
                return_value=MagicMock(
                    username="johndoe",
                    email="john@example.com",
                    id=1,
                ),
            ),
        ):
            response = client.get(
                "/api/auth/me",
                headers={"Authorization": "Bearer fake.jwt.token"},
            )

        assert response.status_code == 200

    def test_me_without_token_returns_401(self, client):
        """Edge case – missing Authorization header returns 401."""
        response = client.get("/api/auth/me")
        assert response.status_code == 401

    def test_me_with_invalid_token_returns_401(self, client):
        """Error path – tampered / expired token returns 401."""
        with patch("app.main.decode_access_token", return_value=None):
            response = client.get(
                "/api/auth/me",
                headers={"Authorization": "Bearer bad.token.here"},
            )

        assert response.status_code == 401