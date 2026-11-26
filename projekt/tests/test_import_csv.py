from pathlib import Path
import duckdb
import pytest

DATA = Path(__file__).resolve().parents[1] / "data"


def upload(client, owner, account, raw):
    return client.post("/accounts/" + account["id"] + "/import/csv", headers=owner,
                       files={"file": ("test.csv", raw, "text/csv")})


def test_mixed_rows_report_reasons_and_only_valid_rows_are_saved(client, owner, account):
    result = upload(client, owner, account, (DATA / "chybne_transakcie.csv").read_bytes())
    assert result.status_code == 200, result.text
    data = result.json()
    assert (data["total_rows"], data["imported"], data["rejected"]) == (10, 3, 7)
    assert {error["row"] for error in data["errors"]} == set(range(5, 12))
    assert all(error["message"] and error["field"] for error in data["errors"])
    assert client.get("/accounts/" + account["id"] + "/transactions", headers=owner).json()["total"] == 3


def test_import_is_idempotent_and_accepts_bom(client, owner, account):
    raw = b"\xef\xbb\xbf" + (DATA / "kontrolny_priklad.csv").read_bytes()
    first = upload(client, owner, account, raw)
    assert first.status_code == 200, first.text
    assert first.json()["imported"] == 8
    second = upload(client, owner, account, raw).json()
    assert second["imported"] == 0 and second["rejected"] == 8


def test_oversized_description_rejects_only_its_row(client, owner, account):
    raw = (
        "date;amount;category;description;external_id\n"
        "2026-11-01;100.00;mzda;Platný riadok;VALID-1\n"
        "2026-11-02;-10.00;potraviny;" + "x" * 131073 + ";LONG-1\n"
    ).encode("utf-8")
    response = upload(client, owner, account, raw)
    assert response.status_code == 200, response.text
    result = response.json()
    assert (result["imported"], result["rejected"]) == (1, 1)
    assert result["errors"][0]["row"] == 3
    assert result["errors"][0]["field"] == "description"


@pytest.mark.parametrize("raw,status", [
    (b"wrong;header\nx;y\n", 422),
    (b"\xff\xfe\x80", 422),
    (b"x" * (2 * 1024 * 1024 + 1), 413),
    (b"date;amount;category;description;external_id\n" + b"2026-01-01;1;mzda;x;a\n" * 5001, 413),
    (b'date;amount;category;description;external_id\n2026-01-01;1;mzda;"unterminated', 422),
], ids=["bad-header", "bad-encoding", "oversize", "too-many-rows", "malformed"])
def test_invalid_file_never_writes_rows(client, owner, account, raw, status):
    result = upload(client, owner, account, raw)
    assert result.status_code == status, result.text
    assert client.get("/accounts/" + account["id"] + "/transactions", headers=owner).json()["total"] == 0


def test_import_checks_membership_and_admin(client, owner, member, stranger, account):
    prefix = "/accounts/" + account["id"]
    client.post(prefix + "/members", headers=owner, json={"email": "member@example.test"})
    raw = (DATA / "sablona.csv").read_bytes()
    assert upload(client, member, account, raw).status_code == 403
    assert upload(client, stranger, account, raw).status_code == 404


def test_write_failure_rolls_back_all_imported_rows(client, owner, account, monkeypatch):
    from server import import_csv
    original = import_csv.insert_transaction
    calls = 0

    def failing_insert(*args, **kwargs):
        nonlocal calls
        calls += 1
        if calls == 2:
            raise duckdb.ConstraintException("simulated disk failure")
        return original(*args, **kwargs)

    monkeypatch.setattr(import_csv, "insert_transaction", failing_insert)
    response = upload(client, owner, account, (DATA / "sablona.csv").read_bytes())
    assert response.status_code == 500
    assert client.get("/accounts/" + account["id"] + "/transactions", headers=owner).json()["total"] == 0
