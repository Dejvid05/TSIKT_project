"""Database behavior: repeatable setup, atomicity and persistence."""
from decimal import Decimal
from uuid import uuid4

import duckdb
import pytest


def test_initialize_is_repeatable_and_keeps_data(tmp_path):
    from server.db import Database

    path = tmp_path / "test.duckdb"
    db = Database(path)
    db.initialize()
    user_id = str(uuid4())
    with db.transaction() as con:
        con.execute(
            "INSERT INTO users (id, email, name, password_hash) VALUES (?, ?, ?, ?)",
            [user_id, "a@example.test", "A", "hashed"],
        )
    db.initialize()
    reopened = Database(path)
    with reopened.connection() as con:
        assert con.execute("SELECT COUNT(*) FROM categories").fetchone()[0] == 8
        assert con.execute("SELECT name FROM users WHERE id = ?", [user_id]).fetchone()[0] == "A"


def test_failed_transaction_rolls_back(tmp_path):
    from server.db import Database

    db = Database(tmp_path / "rollback.duckdb")
    db.initialize()
    with pytest.raises(RuntimeError):
        with db.transaction() as con:
            con.execute(
                "INSERT INTO accounts (id, name, opening_balance) VALUES (?, ?, ?)",
                [str(uuid4()), "Rollback", Decimal("10.00")],
            )
            raise RuntimeError("simulated write failure")
    with db.connection() as con:
        assert con.execute("SELECT COUNT(*) FROM accounts").fetchone()[0] == 0


def test_membership_requires_existing_parent_rows(tmp_path):
    from server.db import Database

    db = Database(tmp_path / "foreign.duckdb")
    db.initialize()
    with pytest.raises(duckdb.ConstraintException):
        with db.transaction() as con:
            con.execute(
                "INSERT INTO account_members VALUES (?, ?, ?)",
                [str(uuid4()), str(uuid4()), "member"],
            )
