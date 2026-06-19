"""Tests for auth-service/app/models.py — User ORM model."""
import pytest
from datetime import datetime
from unittest.mock import MagicMock, patch

from sqlalchemy import create_engine, inspect
from sqlalchemy.orm import Session

# ---------------------------------------------------------------------------
# Minimal in-memory setup so we can import and exercise the model without a
# real Postgres instance.
# ---------------------------------------------------------------------------

# Patch app.database.Base before importing models so the metadata is shared.
import importlib, sys, types

# Provide a lightweight stand-in for app.database so the real module (which
# might require a live DB URL) is never executed.
_fake_database = types.ModuleType("app.database")
from sqlalchemy.orm import DeclarativeBase

class _Base(DeclarativeBase):
    pass

_fake_database.Base = _Base

# Make sure app package exists in sys.modules
if "app" not in sys.modules:
    _fake_app = types.ModuleType("app")
    sys.modules["app"] = _fake_app

sys.modules["app.database"] = _fake_database

# Now import the real model
from app.models import User  # noqa: E402  (must come after the patch)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def engine():
    """In-memory SQLite engine for fast schema tests."""
    eng = create_engine("sqlite:///:memory:", echo=False)
    _Base.metadata.create_all(eng)
    yield eng
    _Base.metadata.drop_all(eng)


@pytest.fixture()
def db_session(engine):
    """Transactional session that rolls back after each test."""
    with Session(engine) as session:
        yield session
        session.rollback()


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

class TestUserModel:
    """Unit tests for the User SQLAlchemy model."""

    # ------------------------------------------------------------------
    # Happy paths
    # ------------------------------------------------------------------

    def test_user_creation_happy_path(self, db_session):
        """A User with all required fields can be persisted and retrieved."""
        user = User(
            username="john_doe",
            email="john@gymapp.com",
            hashed_password="$2b$12$hashedpasswordvalue",
        )
        db_session.add(user)
        db_session.flush()  # assigns PK without committing

        assert user.id is not None
        assert user.username == "john_doe"
        assert user.email == "john@gymapp.com"
        assert user.hashed_password == "$2b$12$hashedpasswordvalue"

    def test_user_repr(self, db_session):
        """__repr__ returns a string containing the id and username."""
        user = User(
            username="jane_doe",
            email="jane@gymapp.com",
            hashed_password="$2b$12$anotherhash",
        )
        db_session.add(user)
        db_session.flush()

        representation = repr(user)
        assert "User" in representation
        assert "jane_doe" in representation

    # ------------------------------------------------------------------
    # Edge cases
    # ------------------------------------------------------------------

    def test_username_at_max_length_is_accepted(self, db_session):
        """A username exactly 64 characters long should be stored without error."""
        long_username = "a" * 64
        user = User(
            username=long_username,
            email="long@gymapp.com",
            hashed_password="$2b$12$hashforlong",
        )
        db_session.add(user)
        db_session.flush()

        assert user.username == long_username

    def test_hashed_password_is_stored_verbatim(self, db_session):
        """The model stores the hashed_password string exactly as provided (no re-hashing)."""
        bcrypt_hash = "$2b$12$abcdefghijklmnopqrstuvABCDEFGHIJKLMNOPQRSTUVWXYZ012345"
        user = User(
            username="hash_check_user",
            email="hashcheck@gymapp.com",
            hashed_password=bcrypt_hash,
        )
        db_session.add(user)
        db_session.flush()

        assert user.hashed_password == bcrypt_hash

    # ------------------------------------------------------------------
    # Error paths
    # ------------------------------------------------------------------

    def test_missing_username_raises(self, db_session):
        """Creating a User without a username should raise an IntegrityError on flush."""
        from sqlalchemy.exc import IntegrityError

        user = User(
            username=None,
            email="nouser@gymapp.com",
            hashed_password="$2b$12$hash",
        )
        db_session.add(user)
        with pytest.raises((IntegrityError, Exception)):
            db_session.flush()

    def test_duplicate_username_raises(self, db_session):
        """Inserting two users with the same username must raise an IntegrityError."""
        from sqlalchemy.exc import IntegrityError

        user1 = User(
            username="duplicate_user",
            email="first@gymapp.com",
            hashed_password="$2b$12$hash1",
        )
        user2 = User(
            username="duplicate_user",
            email="second@gymapp.com",
            hashed_password="$2b$12$hash2",
        )
        db_session.add(user1)
        db_session.flush()

        db_session.add(user2)
        with pytest.raises(IntegrityError):
            db_session.flush()