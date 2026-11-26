from uuid import uuid4


def test_multiple_accounts_and_shared_account_are_isolated(client, owner, member, stranger, account):
    other = client.post("/accounts", headers=owner, json={"name": "Druhý"}).json()
    assert len(client.get("/accounts", headers=owner).json()) == 2
    path = "/accounts/" + account["id"]
    shared = client.post(path + "/members", headers=owner, json={"email": "member@example.test"})
    assert shared.status_code == 201, shared.text
    visible = client.get("/accounts", headers=member).json()
    assert [(row["id"], row["role"]) for row in visible] == [(account["id"], "member")]
    assert client.get(path, headers=member).status_code == 200
    assert client.get("/accounts/" + other["id"], headers=member).status_code == 404
    assert client.get(path, headers=stranger).status_code == 404
    assert client.get("/accounts/" + str(uuid4()), headers=owner).status_code == 404


def test_member_cannot_edit_or_manage_members_and_revocation_is_immediate(client, owner, member, account):
    path = "/accounts/" + account["id"]
    client.post(path + "/members", headers=owner, json={"email": "member@example.test"})
    assert client.put(path, headers=member, json={"name": "Forbidden", "opening_balance": "0"}).status_code == 403
    assert client.get(path + "/members", headers=member).status_code == 403
    users = client.get(path + "/members", headers=owner).json()
    member_id = next(row["user_id"] for row in users if row["role"] == "member")
    owner_id = next(row["user_id"] for row in users if row["role"] == "admin")
    assert client.delete(path + "/members/" + owner_id, headers=owner).status_code == 403
    assert client.delete(path + "/members/" + member_id, headers=owner).status_code == 204
    assert client.get(path, headers=member).status_code == 404


def test_account_update_preserves_membership(client, owner, account):
    response = client.put("/accounts/" + account["id"], headers=owner, json={
        "name": "Premenovaný", "opening_balance": "-12.50",
    })
    assert response.status_code == 200
    assert response.json()["opening_balance"] == "-12.50"
    assert response.json()["role"] == "admin"
