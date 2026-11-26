import streamlit as st
from klient.common import flash, parse_amount


def render(api, account=None):
    st.title("Účty a zdieľanie")
    if account is None:
        st.info("Zatiaľ nemáte dostupný účet. Vytvorte si prvý alebo požiadajte jeho správcu o zdieľanie.")
    with st.expander("Vytvoriť vlastný účet", expanded=account is None):
        with st.form("create_account"):
            name = st.text_input("Názov nového účtu", key="create_account_name")
            balance = st.text_input("Počiatočný zostatok v EUR", value="0,00", key="create_account_balance")
            submit = st.form_submit_button("Vytvoriť účet", type="primary", key="create_account_submit")
        if submit:
            try:
                opening = parse_amount(balance)
            except ValueError as exc:
                st.error(str(exc))
                return
            created = api.request("POST", "/accounts", json={"name": name, "opening_balance": str(opening)})
            st.session_state["pending_account"] = created["id"]
            st.session_state["pending_nav"] = "Prehľad"
            flash("Účet bol vytvorený.")
    if not account:
        return
    if account["role"] != "admin":
        st.info("Vybraný účet môžete čítať. Správu účtu a zdieľanie vykonáva jeho správca.")
        return
    st.subheader("Nastavenia účtu")
    with st.form("account_update_" + account["id"]):
        name = st.text_input("Názov účtu", value=account["name"])
        balance = st.text_input("Počiatočný zostatok", value=account["opening_balance"],
                                help="Stav pred všetkými evidovanými transakciami.")
        submit = st.form_submit_button("Uložiť účet", key="account_update_submit")
    if submit:
        try:
            opening = parse_amount(balance)
        except ValueError as exc:
            st.error(str(exc))
            return
        api.request("PUT", "/accounts/" + account["id"], json={"name": name, "opening_balance": str(opening)})
        flash("Účet bol upravený.")
    st.subheader("Kto má prístup")
    path = "/accounts/" + account["id"] + "/members"
    members = api.request("GET", path)
    st.dataframe([{"Meno": row["name"], "E-mail": row["email"], "Rola": "Správca" if row["role"] == "admin" else "Člen"}
                  for row in members], hide_index=True, width="stretch")
    with st.form("share_" + account["id"]):
        email = st.text_input("E-mail registrovaného používateľa", key="share_email_" + account["id"])
        submit = st.form_submit_button("Pridať člena na čítanie", key="share_submit")
    if submit:
        api.request("POST", path, json={"email": email})
        flash("Člen získal prístup na čítanie.")
    readers = {row["user_id"]: row for row in members if row["role"] == "member"}
    if readers:
        selected = st.selectbox("Člen na odobratie", list(readers),
                                format_func=lambda value: readers[value]["email"], key="remove_member_" + account["id"])
        confirm = st.checkbox("Potvrdzujem odobratie prístupu", key="revoke_confirm_" + account["id"])
        if st.button("Odobrať prístup", disabled=not confirm, key="revoke_submit"):
            api.request("DELETE", path + "/" + selected)
            flash("Prístup bol odobratý.")
