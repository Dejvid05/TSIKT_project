from uuid import uuid4
import pytest


def payload(categories, **changes):
    data = {"date": "2026-10-05", "amount": "-25.50", "category_id": categories["potraviny"]["id"], "description": "Nákup"}
    data.update(changes)
    return data


def test_full_crud_and_decimal_round_trip(client, owner, account, categories):
    path = "/accounts/" + account["id"] + "/transactions"
    created = client.post(path, headers=owner, json=payload(categories))
    assert created.status_code == 201, created.text
    record = created.json()
    assert record["amount"] == "-25.50"
    assert record["kind"] == "expense"
    detail = path + "/" + record["id"]
    assert client.get(detail, headers=owner).json()["description"] == "Nákup"
    updated = client.put(detail, headers=owner, json=payload(categories, amount="-12.30", description="Opravené"))
    assert updated.status_code == 200, updated.text
    assert updated.json()["amount"] == "-12.30"
    assert client.delete(detail, headers=owner).status_code == 204
    assert client.get(detail, headers=owner).status_code == 404


@pytest.mark.parametrize("changes", [
    {"amount": "0"}, {"amount": "1.234"}, {"amount": "NaN"},
    {"amount": "12.00"}, {"date": "2026-02-30"}, {"category_id": str(uuid4())},
    {"date": 0}, {"date": "1704067200"},
])
def test_invalid_transaction_returns_422(client, owner, account, categories, changes):
    path = "/accounts/" + account["id"] + "/transactions"
    response = client.post(path, headers=owner, json=payload(categories, **changes))
    assert response.status_code == 422, response.text
    assert client.get(path, headers=owner).json()["total"] == 0


def test_filters_pagination_and_injection_text(client, owner, account, categories):
    path = "/accounts/" + account["id"] + "/transactions"
    rows = [
        payload(categories, date="2026-10-01", amount="1000", category_id=categories["mzda"]["id"], description="Mzda"),
        payload(categories, date="2026-10-02", description="' OR 1=1 --"),
        payload(categories, date="2026-10-03", amount="-100", category_id=categories["investicie"]["id"]),
    ]
    for row in rows:
        assert client.post(path, headers=owner, json=row).status_code == 201
    response = client.get(path, headers=owner, params={"kind": "investment", "date_from": "2026-10-03", "date_to": "2026-10-03"}).json()
    assert response["total"] == 1
    assert response["items"][0]["kind"] == "investment"
    assert client.get(path, headers=owner, params={"q": "' OR 1=1 --"}).json()["total"] == 1
    page = client.get(path, headers=owner, params={"limit": 1, "offset": 1}).json()
    assert page["total"] == 3 and len(page["items"]) == 1
    assert page["items"][0]["date"] == "2026-10-02"
    assert client.get(path, headers=owner, params={"date_from": "2026-11-01", "date_to": "2026-10-01"}).status_code == 422


def test_duplicate_reference_conflicts_but_same_content_is_allowed(client, owner, account, categories):
    path = "/accounts/" + account["id"] + "/transactions"
    assert client.post(path, headers=owner, json=payload(categories, external_id="A")).status_code == 201
    assert client.post(path, headers=owner, json=payload(categories, external_id="A")).status_code == 409
    assert client.post(path, headers=owner, json=payload(categories, external_id="B")).status_code == 201


def test_transaction_access_on_read_write_and_wrong_account(client, owner, member, stranger, account, categories):
    prefix = "/accounts/" + account["id"]
    client.post(prefix + "/members", headers=owner, json={"email": "member@example.test"})
    path = prefix + "/transactions"
    record = client.post(path, headers=owner, json=payload(categories)).json()
    detail = path + "/" + record["id"]
    assert client.get(detail, headers=member).status_code == 200
    assert client.get(detail, headers=stranger).status_code == 404
    assert client.post(path, headers=member, json=payload(categories)).status_code == 403
    assert client.put(detail, headers=member, json=payload(categories)).status_code == 403
    assert client.delete(detail, headers=member).status_code == 403
    assert client.get(path).status_code == 401
    other = client.post("/accounts", headers=owner, json={"name": "Iný účet"}).json()
    wrong_path = "/accounts/" + other["id"] + "/transactions/" + record["id"]
    assert client.get(wrong_path, headers=owner).status_code == 404
