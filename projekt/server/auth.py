"""Heslá: bcrypt. Relácie: náhodný token, v DB iba jeho SHA-256 hash."""
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import secrets
from uuid import uuid4

import bcrypt
from fastapi import HTTPException

from server.db import one

def token_hash(token: str) -> str:
    return sha256(token.encode("utf-8")).hexdigest()


def register(db, data):
    password_hash = bcrypt.hashpw(data.password.encode("utf-8"), bcrypt.gensalt()).decode()
    with db.transaction() as con:
        if con.execute("SELECT id FROM users WHERE email = ?", [data.email]).fetchone():
            raise HTTPException(409, "Používateľ s týmto e-mailom už existuje.")
        return one(con.execute(
            "INSERT INTO users (id, email, name, password_hash) VALUES (?, ?, ?, ?) "
            "RETURNING id, email, name, created_at",
            [str(uuid4()), data.email, data.name, password_hash],
        ))


def login(db, data):
    with db.connection() as con:
        user = one(con.execute("SELECT * FROM users WHERE email = ?", [data.email]))
    password = data.password.encode("utf-8")
    valid = user is not None and len(password) <= 72 and bcrypt.checkpw(password, user["password_hash"].encode())
    if not valid:
        raise HTTPException(401, "Nesprávny e-mail alebo heslo.", headers={"WWW-Authenticate": "Bearer"})
    token = secrets.token_urlsafe(32)
    expires = datetime.now(timezone.utc) + timedelta(hours=24)
    with db.transaction() as con:
        con.execute(
            "INSERT INTO auth_tokens VALUES (?, ?, ?)",
            [token_hash(token), user["id"], expires],
        )
    user.pop("password_hash")
    return {"access_token": token, "token_type": "bearer", "expires_at": expires, "user": user}


def current_user(db, token: str):
    with db.connection() as con:
        user = one(con.execute(
            "SELECT u.id, u.email, u.name, u.created_at FROM users u "
            "JOIN auth_tokens t ON t.user_id = u.id "
            "WHERE t.token_hash = ? AND t.expires_at > ?",
            [token_hash(token), datetime.now(timezone.utc)],
        ))
    if user is None:
        raise HTTPException(401, "Prihláste sa znova.", headers={"WWW-Authenticate": "Bearer"})
    return user


def logout(db, token: str):
    with db.transaction() as con:
        con.execute("DELETE FROM auth_tokens WHERE token_hash = ?", [token_hash(token)])
