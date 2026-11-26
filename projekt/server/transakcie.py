"""CRUD transakcií; všetky vstupné hodnoty sú SQL parametre."""
from uuid import uuid4
from fastapi import HTTPException
from server.db import many, one
from server.opravnenia import require_account


def validate_category(con, data):
    category = one(con.execute("SELECT * FROM categories WHERE id = ?", [str(data.category_id)]))
    if category is None:
        raise HTTPException(422, "Kategória neexistuje.")
    if (category["kind"] == "income") != (data.amount > 0):
        raise HTTPException(422, "Znamienko sumy nezodpovedá kategórii.")
    return category


def check_reference(con, account_id, external_id, excluding_id=None):
    if external_id is not None and con.execute(
        "SELECT id FROM transactions WHERE account_id = ? AND external_id = ? "
        "AND (? IS NULL OR id <> ?)",
        [str(account_id), external_id, excluding_id, excluding_id],
    ).fetchone():
        raise HTTPException(409, "Transakcia s týmto external_id už existuje.")


def insert_transaction(con, user_id, account_id, data):
    transaction_id = str(uuid4())
    con.execute(
        "INSERT INTO transactions "
        "(id, account_id, category_id, date, amount, description, external_id, created_by) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        [transaction_id, str(account_id), str(data.category_id), data.date,
         data.amount, data.description, data.external_id, str(user_id)],
    )
    return transaction_id


def read_transaction(con, account_id, transaction_id):
    record = one(con.execute(
        "SELECT t.*, c.kind, c.name AS category_name FROM transactions t "
        "JOIN categories c ON c.id = t.category_id WHERE t.account_id = ? AND t.id = ?",
        [str(account_id), str(transaction_id)],
    ))
    if record is None:
        raise HTTPException(404, "Transakcia neexistuje.")
    return record


def list_transactions(db, user_id, account_id, *, date_from=None, date_to=None, category_id=None, kind=None, q=None, limit=50, offset=0):
    if date_from and date_to and date_from > date_to:
        raise HTTPException(422, "Dátum od nesmie byť po dátume do.")
    args = [
        str(account_id), date_from, date_from, date_to, date_to,
        str(category_id) if category_id else None, str(category_id) if category_id else None,
        kind, kind, q, q,
    ]
    with db.connection() as con:
        require_account(con, user_id, account_id)
        total = con.execute(
            "SELECT COUNT(*) FROM transactions t JOIN categories c ON c.id = t.category_id "
            "WHERE t.account_id = ? AND (? IS NULL OR t.date >= ?) AND (? IS NULL OR t.date <= ?) "
            "AND (? IS NULL OR t.category_id = ?) AND (? IS NULL OR c.kind = ?) "
            "AND (? IS NULL OR contains(lower(t.description), lower(?)))", args,
        ).fetchone()[0]
        items = many(con.execute(
            "SELECT t.*, c.kind, c.name AS category_name FROM transactions t "
            "JOIN categories c ON c.id = t.category_id "
            "WHERE t.account_id = ? AND (? IS NULL OR t.date >= ?) AND (? IS NULL OR t.date <= ?) "
            "AND (? IS NULL OR t.category_id = ?) AND (? IS NULL OR c.kind = ?) "
            "AND (? IS NULL OR contains(lower(t.description), lower(?))) "
            "ORDER BY t.date DESC, t.id LIMIT ? OFFSET ?", [*args, limit, offset],
        ))
        return {"items": items, "total": total, "limit": limit, "offset": offset}


def create_transaction(db, user_id, account_id, data):
    with db.transaction() as con:
        require_account(con, user_id, account_id, admin=True)
        validate_category(con, data)
        check_reference(con, account_id, data.external_id)
        transaction_id = insert_transaction(con, user_id, account_id, data)
        return read_transaction(con, account_id, transaction_id)


def get_transaction(db, user_id, account_id, transaction_id):
    with db.connection() as con:
        require_account(con, user_id, account_id)
        return read_transaction(con, account_id, transaction_id)


def update_transaction(db, user_id, account_id, transaction_id, data):
    with db.transaction() as con:
        require_account(con, user_id, account_id, admin=True)
        read_transaction(con, account_id, transaction_id)
        validate_category(con, data)
        check_reference(con, account_id, data.external_id, str(transaction_id))
        con.execute(
            "UPDATE transactions SET date = ?, amount = ?, category_id = ?, description = ?, external_id = ? "
            "WHERE account_id = ? AND id = ?",
            [data.date, data.amount, str(data.category_id), data.description, data.external_id,
             str(account_id), str(transaction_id)],
        )
        return read_transaction(con, account_id, transaction_id)


def delete_transaction(db, user_id, account_id, transaction_id):
    with db.transaction() as con:
        require_account(con, user_id, account_id, admin=True)
        read_transaction(con, account_id, transaction_id)
        con.execute("DELETE FROM transactions WHERE account_id = ? AND id = ?", [str(account_id), str(transaction_id)])
