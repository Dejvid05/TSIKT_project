"""Kontrola členstva sa vykonáva pri čítaní aj zápise na serveri."""
from fastapi import HTTPException
from server.db import one


def require_account(con, user_id, account_id, *, admin=False):
    account = one(con.execute(
        "SELECT a.*, m.role FROM accounts a "
        "JOIN account_members m ON m.account_id = a.id "
        "WHERE a.id = ? AND m.user_id = ?",
        [str(account_id), str(user_id)],
    ))
    if account is None:
        raise HTTPException(404, "Účet neexistuje alebo k nemu nemáte prístup.")
    if admin and account["role"] != "admin":
        raise HTTPException(403, "Táto operácia je dostupná iba správcovi účtu.")
    return account
