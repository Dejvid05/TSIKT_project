from datetime import date
from decimal import Decimal, InvalidOperation

import streamlit as st


KINDS = {
    "expense": "Bežný výdavok",
    "income": "Príjem",
    "investment": "Investícia",
}


def format_money(value):
    return (
        f"{Decimal(str(value)):,.2f}"
        .replace(",", " ")
        .replace(".", ",")
        + " €"
    )


def parse_amount(value, *, positive=False):
    try:
        number = Decimal(value.strip().replace(",", "."))
    except (InvalidOperation, AttributeError) as exc:
        raise ValueError(
            "Zadajte číselnú sumu, napríklad 12,50."
        ) from exc

    if (
        not number.is_finite()
        or abs(number) > Decimal("999999999999.99")
        or number.as_tuple().exponent < -2
    ):
        raise ValueError(
            "Suma musí byť konečné číslo "
            "s najviac dvoma desatinnými miestami."
        )

    if positive and number <= 0:
        raise ValueError("Zadajte sumu väčšiu ako nula.")

    return number


def default_period():
    today = date.today()
    index = today.year * 12 + today.month - 1 - 5
    year, month = divmod(index, 12)

    return date(year, month + 1, 1), today


def clear_session():
    for key in list(st.session_state):
        del st.session_state[key]


def flash(message):
    st.session_state["notice"] = message
    st.rerun()