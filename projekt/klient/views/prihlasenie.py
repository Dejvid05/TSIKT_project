import streamlit as st

from klient.common import clear_session


def render(api):
    st.title("Vaše financie na jednom mieste")
    st.write(
        "Príjmy, výdavky a investície "
        "v prehľadnom osobnom alebo zdieľanom účte."
    )

    login, registration = st.tabs([
        "Prihlásenie",
        "Registrácia",
    ])

    with login:
        with st.form("login_form"):
            email = st.text_input(
                "E-mail",
                key="login_email",
                placeholder="meno@example.test",
            )
            password = st.text_input(
                "Heslo",
                type="password",
                key="login_password",
            )
            submit = st.form_submit_button(
                "Prihlásiť sa",
                key="login_submit",
                type="primary",
            )

        if submit:
            result = api.request(
                "POST",
                "/auth/login",
                json={"email": email, "password": password},
            )

            clear_session()
            st.session_state["access_token"] = result["access_token"]
            st.session_state["user"] = result["user"]
            st.rerun()

    with registration:
        with st.form("registration_form"):
            name = st.text_input("Meno", key="register_name")
            email = st.text_input("E-mail", key="register_email")
            password = st.text_input(
                "Heslo",
                type="password",
                key="register_password",
                help="Aspoň 8 znakov a najviac 72 bajtov v UTF-8.",
            )
            confirmation = st.text_input(
                "Zopakovať heslo",
                type="password",
                key="register_confirmation",
            )
            submit = st.form_submit_button(
                "Vytvoriť používateľa",
                key="register_submit",
                type="primary",
            )

        if submit:
            if password != confirmation:
                st.error("Heslá sa nezhodujú.")
            else:
                api.request(
                    "POST",
                    "/auth/register",
                    json={
                        "name": name,
                        "email": email,
                        "password": password,
                    },
                )
                st.success(
                    "Registrácia je dokončená. "
                    "Prihláste sa v prvej záložke."
                )

    st.caption("Školská aplikácia • Moje financie")
    