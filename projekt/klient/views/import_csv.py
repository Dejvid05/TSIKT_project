from pathlib import Path
import streamlit as st

DATA = Path(__file__).resolve().parents[2] / "data"


def render(api, account):
    st.title("Import CSV")
    st.write("Nahrajte výpis podľa našej šablóny. Každý riadok sa overí samostatne.")
    st.download_button("Stiahnuť vyplnenú šablónu", (DATA / "sablona.csv").read_bytes(),
                        file_name="sablona.csv", mime="text/csv", key="download_template")
    st.caption("UTF-8 · oddeľovač ; · dátum YYYY-MM-DD · desatinná bodka · najviac 2 MiB / 5 000 riadkov")
    st.code("date;amount;category;description;external_id", language=None)
    uploaded = st.file_uploader("CSV súbor", type=["csv"], key="upload_" + account["id"])
    if st.button("Importovať transakcie", type="primary", disabled=uploaded is None, key="import_submit"):
        result = api.request("POST", "/accounts/" + account["id"] + "/import/csv",
                             files={"file": (uploaded.name, uploaded.getvalue(), "text/csv")})
        st.session_state["import_result_" + account["id"]] = result
    result = st.session_state.get("import_result_" + account["id"])
    if result:
        columns = st.columns(3)
        for column, label, value in zip(columns, ["Riadkov spolu", "Uložené", "Odmietnuté"],
                                        [result["total_rows"], result["imported"], result["rejected"]]):
            column.metric(label, value)
        if result["errors"]:
            st.warning("Odmietnuté riadky sa neuložili. Ostatné platné riadky zostali uložené.")
            st.dataframe([{"Riadok": row["row"], "Pole": row["field"], "Dôvod": row["message"]}
                          for row in result["errors"]], hide_index=True, width="stretch")
        else:
            st.success("Všetky riadky boli úspešne importované.")
