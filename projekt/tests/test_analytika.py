from pathlib import Path
import pytest

DATA = Path(__file__).resolve().parents[1] / "data"


def load_control(client, owner, account):
    response = client.post("/accounts/" + account["id"] + "/import/csv", headers=owner,
                           files={"file": ("control.csv", (DATA / "kontrolny_priklad.csv").read_bytes(), "text/csv")})
    assert response.status_code == 200 and response.json()["imported"] == 8, response.text


def test_analytics_keeps_investments_separate_and_uses_exact_money(client, owner, account):
    load_control(client, owner, account)
    response = client.get("/accounts/" + account["id"] + "/analytics", headers=owner,
                          params={"date_from": "2026-10-01", "date_to": "2026-11-30"})
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["summary"] == {
        "income": "1500.00", "expenses": "375.00", "invested": "150.00",
        "remaining": "975.00", "balance_at_end": "1075.00",
    }
    assert {row["category_name"]: row["amount"] for row in data["expenses_by_category"]} == {
        "Bývanie": "300.00", "Potraviny": "75.00",
    }
    assert [row["remaining"] for row in data["monthly_cashflow"]] == ["650.00", "325.00"]


def test_filtered_balance_and_investments_include_earlier_history(client, owner, account):
    load_control(client, owner, account)
    response = client.get("/accounts/" + account["id"] + "/analytics", headers=owner,
                          params={"date_from": "2026-11-01", "date_to": "2026-11-30"})
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["summary"] == {
        "income": "500.00", "expenses": "125.00", "invested": "50.00",
        "remaining": "325.00", "balance_at_end": "1075.00",
    }
    days = {row["date"]: row["balance"] for row in data["daily_balance"]}
    assert days["2026-11-01"] == "1250.00"
    assert days["2026-11-03"] == "1150.00"
    assert days["2026-11-30"] == "1075.00"
    assert data["investment_history"] == [{"month": "2026-11", "invested": "50.00", "cumulative_invested": "150.00"}]


def test_empty_period_and_access_controls(client, owner, member, stranger, account):
    prefix = "/accounts/" + account["id"]
    client.post(prefix + "/members", headers=owner, json={"email": "member@example.test"})
    params = {"date_from": "2026-01-01", "date_to": "2026-01-03"}
    result = client.get(prefix + "/analytics", headers=member, params=params)
    assert result.status_code == 200, result.text
    assert result.json()["summary"]["remaining"] == "0.00"
    assert result.json()["summary"]["balance_at_end"] == "100.00"
    assert len(result.json()["daily_balance"]) == 3
    assert client.get(prefix + "/analytics", headers=stranger, params=params).status_code == 404


def test_invalid_or_excessive_analytics_period_is_rejected(client, owner, account):
    path = "/accounts/" + account["id"] + "/analytics"
    assert client.get(path, headers=owner, params={"date_from": "2026-11-30", "date_to": "2026-11-01"}).status_code == 422
    assert client.get(path, headers=owner, params={"date_from": "2000-01-01", "date_to": "2050-01-01"}).status_code == 422


@pytest.mark.parametrize("explicit_start", [True, False], ids=["explicit-start", "default-start"])
def test_earliest_valid_iso_date_does_not_create_year_zero(client, owner, account, explicit_start):
    params = {"date_to": "0001-01-01"}
    if explicit_start:
        params["date_from"] = "0001-01-01"
    response = client.get("/accounts/" + account["id"] + "/analytics", headers=owner, params=params)
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["summary"]["balance_at_end"] == "100.00"
    assert data["monthly_cashflow"][0]["month"] == "0001-01"
