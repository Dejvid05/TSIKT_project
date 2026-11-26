"""Iba server otvára DuckDB. Každá operácia používa parametrizované SQL."""
from contextlib import contextmanager
from pathlib import Path
from threading import Lock, RLock
from uuid import NAMESPACE_URL, uuid5

import duckdb

CATEGORIES = (
    ("mzda", "Mzda", "income"),
    ("iny_prijem", "Iný príjem", "income"),
    ("byvanie", "Bývanie", "expense"),
    ("potraviny", "Potraviny", "expense"),
    ("doprava", "Doprava", "expense"),
    ("volny_cas", "Voľný čas", "expense"),
    ("ine_vydavky", "Iné výdavky", "expense"),
    ("investicie", "Investície", "investment"),
)
_LOCKS: dict[str, RLock] = {}
_LOCKS_GUARD = Lock()


class Database:
    def __init__(self, path: str | Path):
        self.path = Path(path).resolve()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with _LOCKS_GUARD:
            self._lock = _LOCKS.setdefault(str(self.path), RLock())

    @contextmanager
    def connection(self):
        with self._lock:
            con = duckdb.connect(str(self.path), config={"threads": 2})
            try:
                yield con
            finally:
                con.close()

    @contextmanager
    def transaction(self):
        with self.connection() as con:
            con.execute("BEGIN TRANSACTION")
            try:
                yield con
                con.execute("COMMIT")
            except Exception:
                con.execute("ROLLBACK")
                raise

    def initialize(self) -> None:
        schema = Path(__file__).with_name("schema.sql").read_text(encoding="utf-8")
        with self.transaction() as con:
            con.execute(schema)
            for code, name, kind in CATEGORIES:
                category_id = str(uuid5(NAMESPACE_URL, "moje-financie/category/" + code))
                con.execute(
                    "INSERT INTO categories VALUES (?, ?, ?, ?) ON CONFLICT DO NOTHING",
                    [category_id, code, name, kind],
                )


def one(result):
    row = result.fetchone()
    return dict(zip([col[0] for col in result.description], row)) if row else None


def many(result) -> list[dict]:
    columns = [col[0] for col in result.description]
    return [dict(zip(columns, row)) for row in result.fetchall()]
