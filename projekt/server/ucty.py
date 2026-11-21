"""Účty a členstvá. Používateľ môže mať inú rolu na každom účte."""
from uuid import uuid4
from fastapi import HTTPException

from server.db import many, one
from server.opravnenia import require_account


def list_accounts(db, user_id):
    with db.connection() as con:
        return many(con.execute(
            "SELECT a.*, m.role FROM accounts a JOIN account_members m ON m.account_id = a.id "
            "WHERE m.user_id = ? ORDER BY a.created_at, a.id", [str(user_id)],
        ))


def create_account(db, user_id, data):
    account_id = str(uuid4())
    with db.transaction() as con:
        con.execute(
            "INSERT INTO accounts (id, name, opening_balance) VALUES (?, ?, ?)",
            [account_id, data.name, data.opening_balance],
        )
        con.execute("INSERT INTO account_members VALUES (?, ?, ?)", [account_id, str(user_id), "admin"])
        return require_account(con, user_id, account_id)


def get_account(db, user_id, account_id):
    with db.connection() as con:
        return require_account(con, user_id, account_id)


def update_account(db, user_id, account_id, data):
    with db.transaction() as con:
        require_account(con, user_id, account_id, admin=True)
        con.execute(
            "UPDATE accounts SET name = ?, opening_balance = ? WHERE id = ?",
            [data.name, data.opening_balance, str(account_id)],
        )
        return require_account(con, user_id, account_id)


def list_members(db, user_id, account_id):
    with db.connection() as con:
        require_account(con, user_id, account_id, admin=True)
        return many(con.execute(
            "SELECT u.id AS user_id, u.email, u.name, m.role FROM account_members m "
            "JOIN users u ON u.id = m.user_id WHERE m.account_id = ? ORDER BY m.role, u.email",
            [str(account_id)],
        ))


def add_member(db, user_id, account_id, data):
    with db.transaction() as con:
        require_account(con, user_id, account_id, admin=True)
        user = one(con.execute("SELECT id, email, name FROM users WHERE email = ?", [data.email]))
        if user is None:
            raise HTTPException(404, "Používateľ sa musí najprv zaregistrovať.")
        if con.execute(
            "SELECT role FROM account_members WHERE account_id = ? AND user_id = ?",
            [str(account_id), user["id"]],
        ).fetchone():
            raise HTTPException(409, "Používateľ už má prístup k účtu.")
        con.execute("INSERT INTO account_members VALUES (?, ?, ?)", [str(account_id), user["id"], "member"])
        return {"user_id": user["id"], "email": user["email"], "name": user["name"], "role": "member"}


def remove_member(db, user_id, account_id, member_id):
    with db.transaction() as con:
        require_account(con, user_id, account_id, admin=True)
        row = con.execute(
            "SELECT role FROM account_members WHERE account_id = ? AND user_id = ?",
            [str(account_id), str(member_id)],
        ).fetchone()
        if row is None:
            raise HTTPException(404, "Člen neexistuje.")
        if row[0] == "admin":
            raise HTTPException(403, "Správcovi účtu nemožno odobrať prístup.")
        con.execute(
            "DELETE FROM account_members WHERE account_id = ? AND user_id = ?",
            [str(account_id), str(member_id)],
        )


def list_categories(db):
    with db.connection() as con:
        return many(con.execute("SELECT * FROM categories ORDER BY kind, name"))
