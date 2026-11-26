import pandas as pd
import streamlit as st
from klient.common import default_period, format_money


def render(api, account):
    st.title("Prehľad financií")
    st.caption(account["name"] + " · EUR")
    period = st.date_input("Obdobie", value=default_period(), format="DD.MM.YYYY",
                           key="overview_period_" + account["id"])
    if len(period) != 2:
        st.info("Vyberte začiatok aj koniec obdobia.")
        return
    data = api.request("GET", "/accounts/" + account["id"] + "/analytics",
                       params={"date_from": period[0].isoformat(), "date_to": period[1].isoformat()})
    summary = data["summary"]
    labels = [
        ("Príjmy", "income"), ("Bežné výdavky", "expenses"), ("Investované", "invested"),
        ("Zostáva za obdobie", "remaining"), ("Zostatok ku koncu obdobia", "balance_at_end"),
    ]
    # Tri karty a dve karty zostanú čitateľné aj v užšom okne.
    metric_columns = st.columns(3) + st.columns(2)
    for column, (label, key) in zip(metric_columns, labels):
        column.metric(label, format_money(summary[key]))
    st.caption("Zostáva za obdobie = príjmy − bežné výdavky − investované.")

    left, right = st.columns([1.35, 1])
    with left:
        st.subheader("Mesačný prehľad")
        monthly = pd.DataFrame([{
            "Mesiac": row["month"], "Príjmy": float(row["income"]),
            "Bežné výdavky": float(row["expenses"]), "Investície": float(row["invested"]),
        } for row in data["monthly_cashflow"]])
        st.bar_chart(monthly, x="Mesiac", y=["Príjmy", "Bežné výdavky", "Investície"],
                     color=["#16a085", "#ed7861", "#4c78dd"], stack=False, height=300, y_label="EUR")
    with right:
        st.subheader("Na čo míňate")
        if data["expenses_by_category"]:
            categories = pd.DataFrame([{
                "Kategória": row["category_name"], "Výdavky": float(row["amount"]),
            } for row in data["expenses_by_category"]])
            st.bar_chart(categories, x="Kategória", y="Výdavky", horizontal=True,
                         color="#ed7861", height=300, y_label="EUR")
        else:
            st.info("Za toto obdobie nemáte bežné výdavky.")

    st.subheader("Vývoj zostatku")
    daily = pd.DataFrame([{
        "Dátum": pd.to_datetime(row["date"]), "Zostatok": float(row["balance"]),
    } for row in data["daily_balance"]])
    st.line_chart(daily, x="Dátum", y="Zostatok", color="#16a085", height=260, y_label="EUR")

    st.subheader("Postupne vložené do investícií")
    investment = pd.DataFrame([{
        "Mesiac": row["month"], "Celkom vložené": float(row["cumulative_invested"]),
    } for row in data["investment_history"]])
    st.line_chart(investment, x="Mesiac", y="Celkom vložené", color="#4c78dd", height=240, y_label="EUR")
    st.caption("Graf zobrazuje súčet evidovaných vkladov aj pred začiatkom obdobia. Nevyjadruje trhovú hodnotu ani výnos.")