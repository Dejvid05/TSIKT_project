"""CSV sa najprv štrukturálne overí, potom sa validuje každý riadok."""
import csv
from io import StringIO
import re

from fastapi import HTTPException
from pydantic import ValidationError

from server.db import many
from server.modely import TransactionCreate
from server.opravnenia import require_account
from server.transakcie import insert_transaction

MAX_BYTES = 2 * 1024 * 1024
MAX_ROWS = 5000
HEADERS = ["date", "amount", "category", "description", "external_id"]
# Parser nesmie odmietnuť inak čitateľný súbor skôr než validácia jeho riadkov.
csv.field_size_limit(MAX_BYTES)


def parse_file(raw: bytes):
    if len(raw) > MAX_BYTES:
        raise HTTPException(413, "Súbor môže mať najviac 2 MiB.")
    try:
        reader = csv.reader(StringIO(raw.decode("utf-8-sig"), newline=""), delimiter=";", strict=True)
        if next(reader, None) != HEADERS:
            raise HTTPException(422, "Nesprávna hlavička. Použite poskytnutú CSV šablónu.")
        records = []
        while True:
            line = reader.line_num + 1
            row = next(reader, None)
            if row is None:
                break
            if not row:
                continue
            if len(row) != len(HEADERS):
                raise HTTPException(422, f"Riadok {line} nemá päť stĺpcov.")
            records.append((line, dict(zip(HEADERS, row))))
            if len(records) > MAX_ROWS:
                raise HTTPException(413, "Súbor môže mať najviac 5 000 dátových riadkov.")
        return records
    except (UnicodeDecodeError, csv.Error) as exc:
        raise HTTPException(422, "Súbor musí byť čitateľné CSV v UTF-8 s oddeľovačom ;.") from exc


def import_transactions(db, user_id, account_id, raw: bytes):
    # Prístup sa kontroluje pred parsovaním aj v transakcii pred zápisom.
    with db.connection() as con:
        require_account(con, user_id, account_id, admin=True)
    records = parse_file(raw)
    errors, accepted = [], []
    with db.transaction() as con:
        require_account(con, user_id, account_id, admin=True)
        categories = {row["code"]: row for row in many(con.execute("SELECT * FROM categories"))}
        references = {
            row[0] for row in con.execute(
                "SELECT external_id FROM transactions WHERE account_id = ? AND external_id IS NOT NULL",
                [str(account_id)],
            ).fetchall()
        }
        for line, row in records:
            def reject(field, message):
                errors.append({"row": line, "field": field, "message": message})

            category = categories.get(row["category"].strip())
            if category is None:
                reject("category", "Kategória neexistuje.")
                continue
            if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", row["date"]):
                reject("date", "Dátum musí mať formát YYYY-MM-DD.")
                continue
            try:
                data = TransactionCreate(
                    date=row["date"], amount=row["amount"], category_id=category["id"],
                    description=row["description"], external_id=row["external_id"],
                )
            except ValidationError as exc:
                for error in exc.errors(include_url=False, include_input=False):
                    reject(str(error["loc"][0]), error["msg"])
                continue
            if (category["kind"] == "income") != (data.amount > 0):
                reject("amount", "Znamienko sumy nezodpovedá kategórii.")
                continue
            if data.external_id in references:
                reject("external_id", "Duplicitný identifikátor v účte alebo súbore.")
                continue
            references.add(data.external_id)
            accepted.append(data)
        for data in accepted:
            insert_transaction(con, user_id, account_id, data)
    return {
        "total_rows": len(records), "imported": len(accepted),
        "rejected": len(records) - len(accepted), "errors": errors,
    }
