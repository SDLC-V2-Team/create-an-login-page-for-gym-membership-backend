"""Tests for auth-service/app/schemas.py"""
import sys
import os
from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

# Ensure the auth-service/app directory is importable
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "auth-service"))

from app.schemas import UserRegister, UserLogin, UserPublic, TokenResponse


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def make_user_public_data(**overrides):
    base = {
        "id": 1,
        "username": "gymrat",
        "email": "gymrat@example.com",
        "created_at": datetime(2024, 1, 15, 10, 30, 0, tzinfo=timezone.utc),
    }
    base.update(overrides)
    return base


# ---------------------------------------------------------------------------
# Happy path
# ---------------------------------------------------------------------------

class TestUserRegisterHappyPath:
    def test_valid_registration(self):
        data = {
            "username": "gymrat",
            "email": "gymrat@example.com",
            "password": "Str0ngP@ss",
        }
        user = UserRegister(**data)
        assert user.username == "gymrat"
        assert user.email == "gymrat@example.com"
        assert user.password == "Str0ngP@ss"

    def test_username_at_boundary_lengths(self):
        """Username of exactly 3 and 64 chars should be accepted."""
        short_user = UserRegister(username="abc", email="a@b.com", password="password1")
        assert short_user.username == "abc"

        long_username = "x" * 64
        long_user = UserRegister(username=long_username, email="a@b.com", password="password1")
        assert long_user.username == long_username


class TestUserLoginHappyPath:
    def test_valid_login(self):
        login = UserLogin(username="gymrat", password="mypassword")
        assert login.username == "gymrat"
        assert login.password == "mypassword"


class TestTokenResponseHappyPath:
    def test_valid_token_response(self):
        user_data = make_user_public_data()
        user_public = UserPublic(**user_data)

        token = TokenResponse(
            access_token="eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.example",
            token_type="bearer",
            expires_in=3600,
            user=user_public,
        )

        assert token.access_token == "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.example"
        assert token.token_type == "bearer"
        assert token.expires_in == 3600
        assert token.user.username == "gymrat"
        assert token.user.email == "gymrat@example.com"

    def test_token_response_default_token_type(self):
        """token_type defaults to 'bearer' when not supplied."""
        user_public = UserPublic(**make_user_public_data())
        token = TokenResponse(
            access_token="some.token.here",
            expires_in=1800,
            user=user_public,
        )
        assert token.token_type == "bearer"


# ---------------------------------------------------------------------------
# Error paths
# ---------------------------------------------------------------------------

class TestUserRegisterErrorPath:
    def test_invalid_email_raises(self):
        with pytest.raises(ValidationError) as exc_info:
            UserRegister(username="gymrat", email="not-an-email", password="Str0ngP@ss")
        errors = exc_info.value.errors()
        assert any(e["loc"] == ("email",) for e in errors)

    def test_password_too_short_raises(self):
        with pytest.raises(ValidationError) as exc_info:
            UserRegister(username="gymrat", email="gymrat@example.com", password="short")
        errors = exc_info.value.errors()
        assert any(e["loc"] == ("password",) for e in errors)

    def test_username_too_short_raises(self):
        with pytest.raises(ValidationError) as exc_info:
            UserRegister(username="ab", email="gymrat@example.com", password="Str0ngP@ss")
        errors = exc_info.value.errors()
        assert any(e["loc"] == ("username",) for e in errors)

    def test_username_too_long_raises(self):
        with pytest.raises(ValidationError) as exc_info:
            UserRegister(
                username="x" * 65,
                email="gymrat@example.com",
                password="Str0ngP@ss",
            )
        errors = exc_info.value.errors()
        assert any(e["loc"] == ("username",) for e in errors)

    def test_missing_required_fields_raises(self):
        with pytest.raises(ValidationError):
            UserRegister(username="gymrat")


# ---------------------------------------------------------------------------
# Edge cases
# ---------------------------------------------------------------------------

class TestUserPublicFromAttributes:
    def test_from_orm_like_object(self):
        """UserPublic supports from_attributes=True (ORM mode)."""

        class FakeORMUser:
            id = 42
            username = "ormuser"
            email = "ormuser@gym.io"
            created_at = datetime(2024, 6, 1, 8, 0, 0, tzinfo=timezone.utc)

        user = UserPublic.model_validate(FakeORMUser())
        assert user.id == 42
        assert user.username == "ormuser"
        assert user.email == "ormuser@gym.io"

    def test_user_public_never_contains_password_field(self):
        """UserPublic schema must not expose a password / hash field."""
        user = UserPublic(**make_user_public_data())
        assert not hasattr(user, "password")
        assert not hasattr(user, "hashed_password")
        user_dict = user.model_dump()
        assert "password" not in user_dict
        assert "hashed_password" not in user_dict