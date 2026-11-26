"""Spustenie z koreňa: python -m streamlit run klient/app.py."""
import os
from pathlib import Path
import sys

# Streamlit spúšťa súbor z klient/; koreň projektu sprístupníme ako balíky.
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st
from klient.api_client import ApiClient, ApiError
from klient.common import clear_session
from klient.views import prihlasenie, prehlad, transakcie, import_csv, ucty

st.set_page_config(page_title="Moje financie", page_icon="💶", layout="wide")
st.markdown("""
<style>
[data-testid="stAppViewContainer"] {background: #0e1117;}
[data-testid="stSidebar"] {background: #161b26;}
[data-testid="stHeader"] {background: #0e1117;}
[data-testid="stMetric"] {background: #1b2230; border: 1px solid #303b4e; border-radius: 12px; padding: 16px;}
[data-testid="stMetricValue"] {font-size: 1.65rem;}
.block-container {padding-top: 2rem; max-width: 1600px;}
h1,h2,h3 {color: #e6edf3;}
</style>
""", unsafe_allow_html=True)


def main():
    with ApiClient(os.environ.get("API_BASE_URL", "http://127.0.0.1:8000"),
                   st.session_state.get("access_token")) as api:
        notice = st.session_state.pop("notice", None)
        if notice:
            st.success(notice)
        if not api.token:
            prihlasenie.render(api)
            return
        # Odhlásenie musí zostať dostupné aj počas výpadku servera.
        with st.sidebar:
            st.title("Moje financie")
            st.caption(st.session_state.get("user", {}).get("name", ""))
            if st.button("Odhlásiť sa", key="logout", width="stretch"):
                try:
                    api.request("POST", "/auth/logout")
                except ApiError:
                    # Server môže byť offline; miestny token vždy odstránime.
                    pass
                finally:
                    clear_session()
                st.rerun()
        user = api.request("GET", "/auth/me")
        st.session_state["user"] = user
        accounts = api.request("GET", "/accounts")
        with st.sidebar:
            st.divider()
            if not accounts:
                account = None
                section = "Účty a zdieľanie"
            else:
                by_id = {row["id"]: row for row in accounts}
                pending = st.session_state.pop("pending_account", None)
                if pending in by_id:
                    st.session_state["selected_account"] = pending
                if st.session_state.get("selected_account") not in by_id:
                    st.session_state["selected_account"] = accounts[0]["id"]
                selected = st.selectbox("Vybraný účet", list(by_id),
                                         format_func=lambda value: by_id[value]["name"], key="selected_account")
                account = by_id[selected]
                st.caption("Rola: " + ("správca" if account["role"] == "admin" else "člen – čítanie"))
                sections = ["Prehľad", "Transakcie"]
                if account["role"] == "admin":
                    sections.append("Import CSV")
                sections.append("Účty a zdieľanie")
                pending_nav = st.session_state.pop("pending_nav", None)
                if pending_nav in sections:
                    st.session_state["nav"] = pending_nav
                if st.session_state.get("nav") not in sections:
                    st.session_state["nav"] = sections[0]
                section = st.radio("Navigácia", sections, key="nav")
        if section == "Účty a zdieľanie":
            ucty.render(api, account)
        elif section == "Prehľad":
            prehlad.render(api, account)
        elif section == "Transakcie":
            transakcie.render(api, account, api.request("GET", "/categories"))
        elif section == "Import CSV":
            import_csv.render(api, account)


try:
    main()
except ApiError as error:
    if error.status_code == 401 and st.session_state.get("access_token"):
        clear_session()
        st.session_state["notice"] = "Prihlásenie vypršalo. Prihláste sa znova."
        st.rerun()
    else:
        st.error(error.detail)
