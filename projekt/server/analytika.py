"""Agregácie sa počítajú v DuckDB; Python iba doplní prázdne mesiace."""
from datetime import date
from decimal import Decimal
from fastapi import HTTPException

from server.db import many, one
from server.opravnenia import require_account

ZERO = Decimal("0.00")


def default_period(end=None):
    end = end or date.today()
    index = max(12, end.year * 12 + end.month - 1 - 5)
    year, month = divmod(index, 12)
    return date(year, month + 1, 1), end


def month_keys(start, end):
    current = start.replace(day=1)
    while current <= end:
        yield f"{current.year:04d}-{current.month:02d}"
        if (current.year, current.month) == (end.year, end.month):
            break
        current = date(current.year + current.month // 12, current.month % 12 + 1, 1)


def analytics(db, user_id, account_id, date_from=None, date_to=None):
    default_start, end = default_period(date_to)
    start = date_from or default_start
    if start > end:
        raise HTTPException(422, "Dátum od nesmie byť po dátume do.")
    if (end - start).days > 3660:
        raise HTTPException(422, "Zvoľte obdobie najviac 10 rokov.")
    with db.connection() as con:
        account = require_account(con, user_id, account_id)
        args = [str(account_id), start, end]
        summary = one(con.execute(
            "SELECT COALESCE(SUM(CASE WHEN c.kind = 'income' THEN t.amount ELSE 0 END), 0) AS income, "
            "COALESCE(-SUM(CASE WHEN c.kind = 'expense' THEN t.amount ELSE 0 END), 0) AS expenses, "
            "COALESCE(-SUM(CASE WHEN c.kind = 'investment' THEN t.amount ELSE 0 END), 0) AS invested, "
            "COALESCE(SUM(t.amount), 0) AS remaining FROM transactions t "
            "JOIN categories c ON c.id = t.category_id "
            "WHERE t.account_id = ? AND t.date BETWEEN ? AND ?", args,
        ))
        for key in summary:
            summary[key] = Decimal(summary[key]).quantize(Decimal("0.01"))
        months = many(con.execute(
            "SELECT strftime(date_trunc('month', t.date), '%Y-%m') AS month, "
            "SUM(CASE WHEN c.kind = 'income' THEN t.amount ELSE 0 END) AS income, "
            "-SUM(CASE WHEN c.kind = 'expense' THEN t.amount ELSE 0 END) AS expenses, "
            "-SUM(CASE WHEN c.kind = 'investment' THEN t.amount ELSE 0 END) AS invested, "
            "SUM(t.amount) AS remaining FROM transactions t JOIN categories c ON c.id = t.category_id "
            "WHERE t.account_id = ? AND t.date BETWEEN ? AND ? GROUP BY 1 ORDER BY 1", args,
        ))
        by_month = {row["month"]: row for row in months}
        monthly = [
            by_month.get(key, {"month": key, "income": ZERO, "expenses": ZERO, "invested": ZERO, "remaining": ZERO})
            for key in month_keys(start, end)
        ]
        expenses = many(con.execute(
            "SELECT c.id AS category_id, c.name AS category_name, -SUM(t.amount) AS amount "
            "FROM transactions t JOIN categories c ON c.id = t.category_id "
            "WHERE t.account_id = ? AND t.date BETWEEN ? AND ? AND c.kind = 'expense' "
            "GROUP BY c.id, c.name ORDER BY amount DESC, c.name", args,
        ))
        before = con.execute(
            "SELECT COALESCE(SUM(amount), 0) FROM transactions WHERE account_id = ? AND date < ?",
            [str(account_id), start],
        ).fetchone()[0]
        opening = account["opening_balance"] + before
        daily = many(con.execute(
            "WITH days AS ("
            " SELECT CAST(day AS DATE) AS date FROM generate_series(CAST(? AS DATE), CAST(? AS DATE), INTERVAL '1 day') s(day)"
            "), movements AS ("
            " SELECT date, SUM(amount) AS amount FROM transactions WHERE account_id = ? AND date BETWEEN ? AND ? GROUP BY date"
            ") SELECT d.date, CAST(? AS DECIMAL(38,2)) + "
            "SUM(COALESCE(m.amount, 0)) OVER (ORDER BY d.date) AS balance "
            "FROM days d LEFT JOIN movements m ON m.date = d.date ORDER BY d.date",
            [start, end, str(account_id), start, end, opening],
        ))
        summary["balance_at_end"] = daily[-1]["balance"]
        cumulative = con.execute(
            "SELECT COALESCE(-SUM(t.amount), 0) FROM transactions t JOIN categories c ON c.id = t.category_id "
            "WHERE t.account_id = ? AND t.date < ? AND c.kind = 'investment'",
            [str(account_id), start],
        ).fetchone()[0]
        investment_history = []
        for row in monthly:
            cumulative += row["invested"]
            investment_history.append({
                "month": row["month"], "invested": row["invested"], "cumulative_invested": cumulative,
            })
        return {
            "summary": summary, "monthly_cashflow": monthly, "expenses_by_category": expenses,
            "daily_balance": daily, "investment_history": investment_history,
        }
