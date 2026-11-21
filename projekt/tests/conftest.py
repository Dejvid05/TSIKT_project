from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def fast_bcrypt_in_tests(monkeypatch):
    # Rovnaký bcrypt; nižšia cena iba v testoch, produkcia používa default 12.
    import bcrypt
    original = bcrypt.gensalt
    monkeypatch.setattr(bcrypt, "gensalt", lambda: original(rounds=4))


@pytest.fixture
def client(tmp_path):
    from server.api import create_app
    with TestClient(create_app(tmp_path / "api.duckdb")) as http:
        yield http


def register_and_login(client, email, name="Ukážkový používateľ"):
    response = client.post("/auth/register", json={
        "email": email, "name": name, "password": "Testovacie2026!",
    })
    assert response.status_code == 201, response.text
    response = client.post("/auth/login", json={"email": email, "password": "Testovacie2026!"})
    assert response.status_code == 200, response.text
    return {"Authorization": "Bearer " + response.json()["access_token"]}


@pytest.fixture
def owner(client):
    return register_and_login(client, "owner@example.test", "Správca")


@pytest.fixture
def member(client):
    return register_and_login(client, "member@example.test", "Člen")


@pytest.fixture
def stranger(client):
    return register_and_login(client, "other@example.test", "Iný používateľ")


@pytest.fixture
def account(client, owner):
    response = client.post("/accounts", headers=owner, json={"name": "Testovací účet", "opening_balance": "100.00"})
    assert response.status_code == 201, response.text
    return response.json()


@pytest.fixture
def categories(client, owner):
    response = client.get("/categories", headers=owner)
    assert response.status_code == 200
    return {row["code"]: row for row in response.json()}
