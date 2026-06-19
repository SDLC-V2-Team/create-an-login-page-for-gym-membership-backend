"""Tests for auth-service/app/crud.py — CRUD helpers for User records."""
import pytest
from unittest.mock import MagicMock, patch

from app.crud import get_user_by_username, get_user_by_email, create_user
from app.models import User
from app.schemas import UserRegister


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture()
def mock_db():
    """Return a MagicMock that mimics a SQLAlchemy Session."""
    return MagicMock()


@pytest.fixture()
def sample_user():
    """Return a pre-built User ORM instance."""
    user = User()
    user.id = 1
    user.username = "john_doe"
    user.email = "john@example.com"
    user.hashed_password = "$2b$12$hashedpassword"
    return user


@pytest.fixture()
def register_payload():
    """Return a UserRegister schema instance."""
    return UserRegister(
        username="john_doe",
        email="john@example.com",
        password="SecurePass123!",
    )


# ---------------------------------------------------------------------------
# get_user_by_username
# ---------------------------------------------------------------------------

def test_get_user_by_username_found(mock_db, sample_user):
    """Happy path: returns the User when username exists in the DB."""
    mock_db.execute.return_value.scalar_one_or_none.return_value = sample_user

    result = get_user_by_username(mock_db, "john_doe")

    assert result is sample_user
    assert result.username == "john_doe"
    mock_db.execute.assert_called_once()


def test_get_user_by_username_not_found(mock_db):
    """Error path: returns None when username does not exist."""
    mock_db.execute.return_value.scalar_one_or_none.return_value = None

    result = get_user_by_username(mock_db, "ghost_user")

    assert result is None
    mock_db.execute.assert_called_once()


# ---------------------------------------------------------------------------
# get_user_by_email
# ---------------------------------------------------------------------------

def test_get_user_by_email_found(mock_db, sample_user):
    """Happy path: returns the User when email exists in the DB."""
    mock_db.execute.return_value.scalar_one_or_none.return_value = sample_user

    result = get_user_by_email(mock_db, "john@example.com")

    assert result is sample_user
    assert result.email == "john@example.com"
    mock_db.execute.assert_called_once()


def test_get_user_by_email_not_found(mock_db):
    """Error path: returns None when email does not exist."""
    mock_db.execute.return_value.scalar_one_or_none.return_value = None

    result = get_user_by_email(mock_db, "nobody@example.com")

    assert result is None
    mock_db.execute.assert_called_once()


# ---------------------------------------------------------------------------
# create_user
# ---------------------------------------------------------------------------

def test_create_user_happy_path(mock_db, register_payload):
    """Happy path: persists and returns a new User with expected attributes."""
    created_user = User()
    created_user.id = 42
    created_user.username = register_payload.username
    created_user.email = register_payload.email
    created_user.hashed_password = "$2b$12$somehash"

    # db.refresh updates the user in-place; simulate by patching its side-effect
    def fake_refresh(user_obj):
        user_obj.id = 42

    mock_db.refresh.side_effect = fake_refresh

    with patch("app.crud.hash_password", return_value="$2b$12$somehash") as mock_hash:
        result = create_user(mock_db, register_payload)

    mock_hash.assert_called_once_with(register_payload.password)
    mock_db.add.assert_called_once()
    mock_db.commit.assert_called_once()
    mock_db.refresh.assert_called_once()

    added_user = mock_db.add.call_args[0][0]
    assert added_user.username == register_payload.username
    assert added_user.email == register_payload.email
    assert added_user.hashed_password == "$2b$12$somehash"


def test_create_user_password_is_hashed(mock_db, register_payload):
    """Edge case: plain-text password must never be stored; only the hash is persisted."""
    plain_password = register_payload.password
    fake_hash = "$2b$12$verysecurehash"

    with patch("app.crud.hash_password", return_value=fake_hash):
        create_user(mock_db, register_payload)

    added_user = mock_db.add.call_args[0][0]
    assert added_user.hashed_password != plain_password
    assert added_user.hashed_password == fake_hash