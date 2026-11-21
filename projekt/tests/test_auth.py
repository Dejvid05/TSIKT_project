from datetime import datetime, timedelta, timezone

import bcrypt
import pytest


def test_registration_normalizes_email_and_only_stores_password_hash(client):
    response = client.post("/auth/register", json={
        "name": " Anna ", "email": " ANNA@EXAMPLE.TEST ", "password": "Testovacie2026!",
    })
    assert response.status_code == 201
    assert response.json()["email"] == "anna@example.test"
    assert response.json()["name"] == "Anna"
    assert "password" not in response.text
    with client.app.state.db.connection() as con:
        stored = con.execute("SELECT password_hash FROM users").fetchone()[0]
    assert stored != "Testovacie2026!"
    assert bcrypt.checkpw(b"Testovacie2026!", stored.encode())


def test_duplicate_email_and_invalid_password(client, owner):
    assert client.post("/auth/register", json={
        "name": "O", "email": "OWNER@example.test", "password": "Testovacie2026!",
    }).status_code == 409
    for password in ("short", "ž" * 37):
        assert client.post("/auth/register", json={
            "name": "O", "email": "new@example.test", "password": password,
        }).status_code == 422


def test_login_logout_invalid_and_missing_tokens(client, owner):
    assert client.post("/auth/login", json={
        "email": "owner@example.test", "password": "wrong",
    }).status_code == 401
    assert client.get("/auth/me").status_code == 401
    assert client.get("/auth/me", headers={"Authorization": "Bearer invalid"}).status_code == 401
    assert client.get("/auth/me", headers=owner).json()["email"] == "owner@example.test"
    with client.app.state.db.connection() as con:
        token_hash = con.execute("SELECT token_hash FROM auth_tokens").fetchone()[0]
    assert token_hash not in owner["Authorization"]
    assert client.post("/auth/logout", headers=owner).status_code == 204
    assert client.get("/auth/me", headers=owner).status_code == 401


def test_expired_token_is_rejected(client, owner):
    with client.app.state.db.transaction() as con:
        con.execute("UPDATE auth_tokens SET expires_at = ?", [datetime.now(timezone.utc) - timedelta(seconds=1)])
    assert client.get("/auth/me", headers=owner).status_code == 401


def test_docs_and_bearer_security_are_available(client):
    assert client.get("/docs").status_code == 200
    schema = client.get("/openapi.json").json()
    assert schema["components"]["securitySchemes"]["HTTPBearer"]["scheme"] == "bearer"
