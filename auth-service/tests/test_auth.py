"""Basic API tests using an in-memory SQLite override for speed."""
import os

os.environ.setdefault("DATABASE_URL", "sqlite+pysqlite:///:memory:")

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402

client = TestClient(app)


def test_register_and_login():
    reg = client.post(
        "/api/auth/register",
        json={"username": "jane", "email": "jane@example.com", "password": "supersecret"},
    )
    assert reg.status_code == 201, reg.text

    login = client.post(
        "/api/auth/login", json={"username": "jane", "password": "supersecret"}
    )
    assert login.status_code == 200, login.text
    token = login.json()["access_token"]

    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["username"] == "jane"


def test_login_rejects_bad_password():
    client.post(
        "/api/auth/register",
        json={"username": "bob", "email": "bob@example.com", "password": "correcthorse"},
    )
    resp = client.post(
        "/api/auth/login", json={"username": "bob", "password": "wrongpass"}
    )
    assert resp.status_code == 401
