"""Tests for auth-service/app/security.py — bcrypt hashing and JWT utilities."""
import time
from datetime import datetime, timedelta, timezone
from unittest.mock import patch, MagicMock

import pytest
from jose import jwt

from app.security import (
    hash_password,
    verify_password,
    create_access_token,
    decode_access_token,
)
from app.config import get_settings

settings = get_settings()


# ---------------------------------------------------------------------------
# hash_password / verify_password
# ---------------------------------------------------------------------------

class TestHashAndVerifyPassword:
    def test_happy_path_hash_and_verify(self):
        """Hashing a password and verifying the same plaintext returns True."""
        plain = "GymMember@2024!"
        hashed = hash_password(plain)

        assert hashed != plain, "Hash must differ from plaintext"
        assert hashed.startswith("$2b$"), "Hash must be a bcrypt hash"
        assert verify_password(plain, hashed) is True

    def test_error_path_wrong_password(self):
        """Verifying with a wrong password returns False."""
        plain = "CorrectHorse99"
        hashed = hash_password(plain)

        assert verify_password("WrongPassword!", hashed) is False

    def test_edge_case_empty_password(self):
        """Empty string can be hashed and verified correctly."""
        plain = ""
        hashed = hash_password(plain)

        assert verify_password(plain, hashed) is True
        assert verify_password("notempty", hashed) is False


# ---------------------------------------------------------------------------
# create_access_token / decode_access_token
# ---------------------------------------------------------------------------

class TestJWTTokens:
    def test_happy_path_create_and_decode_token(self):
        """Creating a token for a subject and decoding returns the same subject."""
        subject = "member_001"
        token, expires_in = create_access_token(subject)

        assert isinstance(token, str) and len(token) > 0
        assert expires_in == settings.session_expire_minutes * 60

        decoded_subject = decode_access_token(token)
        assert decoded_subject == subject

    def test_error_path_invalid_token(self):
        """A tampered / invalid JWT string returns None."""
        invalid_token = "this.is.not.a.valid.jwt"
        result = decode_access_token(invalid_token)
        assert result is None

    def test_error_path_token_signed_with_wrong_secret(self):
        """A token signed with a different secret returns None."""
        payload = {
            "sub": "attacker",
            "exp": datetime.now(timezone.utc) + timedelta(minutes=30),
        }
        forged_token = jwt.encode(payload, "wrong-secret", algorithm=settings.jwt_algorithm)

        result = decode_access_token(forged_token)
        assert result is None

    def test_edge_case_expired_token(self):
        """A token with an already-past expiry returns None."""
        payload = {
            "sub": "expired_member",
            "exp": datetime.now(timezone.utc) - timedelta(seconds=1),
        }
        expired_token = jwt.encode(
            payload, settings.jwt_secret, algorithm=settings.jwt_algorithm
        )

        result = decode_access_token(expired_token)
        assert result is None