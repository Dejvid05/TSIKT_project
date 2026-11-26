from datetime import date
import streamlit as st
from klient.common import KINDS, default_period, flash, format_money, parse_amount


def transaction_form(api, account, categories, prefix, existing=None):
    kinds = list(KINDS)
    initial_kind = existing["kind"] if existing else "expense"
    # Typ je mimo formulára, aby sa kategórie obnovili ihneď po výbere.
    kind = st.selectbox("Typ transakcie", kinds, index=kinds.index(initial_kind),
                        format_func=KINDS.get, key=prefix + "_kind")
    available = [row for row in categories if row["kind"] == kind]
    ids = [row["id"] for row in available]
    names = {row["id"]: row["name"] for row in available}
    initial_category = existing["category_id"] if existing and existing["category_id"] in ids else ids[0]
    with st.form(prefix + "_form", clear_on_submit=existing is None):
        category_id = st.selectbox("Kategória", ids, index=ids.index(initial_category),
                                   format_func=names.get, key=prefix + "_category_" + kind)
        day = st.date_input("Dátum", value=date.fromisoformat(existing["date"]) if existing else date.today(),
                            format="DD.MM.YYYY", key=prefix + "_date")
        amount = st.text_input("Suma v EUR", value=str(abs(parse_amount(existing["amount"]))) if existing else "",
                                placeholder="12,50", key=prefix + "_amount")
        description = st.text_input("Popis", value=existing["description"] if existing else "",
                                    max_chars=500, key=prefix + "_description")
        submit = st.form_submit_button("Uložiť zmeny" if existing else "Pridať transakciu",
                                        key=prefix + "_submit", type="primary")
    if submit:
        try:
            number = parse_amount(amount, positive=True)
        except ValueError as exc:
            st.error(str(exc))
            return
        signed = number if kind == "income" else -number
        data = {"date": day.isoformat(), "amount": str(signed), "category_id": category_id,
                "description": description, "external_id": existing.get("external_id") if existing else None}
        path = "/accounts/" + account["id"] + "/transactions"
        api.request("PUT" if existing else "POST", path + ("/" + existing["id"] if existing else ""), json=data)
        flash("Zmeny boli uložené." if existing else "Transakcia bola pridaná.")


def render(api, account, categories):
    st.title("Transakcie")
    account_id = account["id"]
    filters = st.columns([1.7, 1, 1, 1.2])
    with filters[0]:
        period = st.date_input("Obdobie", value=default_period(), format="DD.MM.YYYY", key="tx_period_" + account_id)
    with filters[1]:
        kind = st.selectbox("Typ", [""] + list(KINDS), format_func=lambda value: KINDS.get(value, "Všetky"),
                            key="tx_kind_" + account_id)
    with filters[2]:
        names = {row["id"]: row["name"] for row in categories}
        category = st.selectbox("Kategória", [""] + list(names),
                                format_func=lambda value: names.get(value, "Všetky"), key="tx_category_" + account_id)
    with filters[3]:
        query = st.text_input("Hľadať v popise", max_chars=200, key="tx_query_" + account_id)
    if len(period) != 2:
        st.info("Vyberte celé obdobie.")
        return
    params = {"date_from": period[0].isoformat(), "date_to": period[1].isoformat(), "limit": 50}
    for key, value in (("kind", kind), ("category_id", category), ("q", query)):
        if value:
            params[key] = value
    page_key = "tx_page_" + account_id
    page = st.session_state.get(page_key, 1)
    params["offset"] = (page - 1) * 50
    path = "/accounts/" + account_id + "/transactions"
    result = api.request("GET", path, params=params)
    pages = max(1, (result["total"] + 49) // 50)
    if page > pages:
        st.session_state[page_key] = 1
        params["offset"] = 0
        result = api.request("GET", path, params=params)
    st.caption(f"Nájdených transakcií: {result['total']}")
    rows = result["items"]
    if rows:
        st.dataframe([{
            "Dátum": row["date"], "Typ": KINDS[row["kind"]], "Kategória": row["category_name"],
            "Suma": format_money(row["amount"]), "Popis": row["description"],
        } for row in rows], hide_index=True, width="stretch")
    else:
        st.info("Pre zvolené filtre zatiaľ nemáte transakcie.")
    st.number_input("Strana", min_value=1, max_value=pages, step=1, key=page_key)

    if account["role"] != "admin":
        st.caption("K tomuto účtu máte prístup na čítanie.")
        return
    with st.expander("Nová transakcia", expanded=True):
        transaction_form(api, account, categories, "new_" + account_id)
    if rows:
        with st.expander("Upraviť alebo zmazať transakciu"):
            by_id = {row["id"]: row for row in rows}
            selected = st.selectbox(
                "Záznam na úpravu", [""] + list(by_id),
                format_func=lambda value: (by_id[value]["date"] + " · " + by_id[value]["description"]
                                           + " · " + format_money(by_id[value]["amount"])) if value else "Vyberte záznam",
                key="edit_selected_" + account_id,
            )
            if selected:
                transaction_form(api, account, categories, "edit_" + selected, by_id[selected])
                confirm = st.checkbox("Potvrdzujem zmazanie tohto záznamu", key="delete_confirm_" + selected)
                if st.button("Zmazať transakciu", disabled=not confirm, key="delete_" + selected):
                    api.request("DELETE", path + "/" + selected)
                    flash("Transakcia bola zmazaná.")
