"""All SQL lives here. Every function takes an open sqlite3 connection."""
import sqlite3
from typing import Dict, List, Optional

from .months import shift_month

# ---------------------------------------------------------------- categories


def list_categories(db, kind: Optional[str] = None, include_archived: bool = False):
    sql = "SELECT * FROM categories WHERE 1=1"
    args = []
    if kind:
        sql += " AND kind = ?"
        args.append(kind)
    if not include_archived:
        sql += " AND archived = 0"
    sql += " ORDER BY kind DESC, name COLLATE NOCASE"
    return db.execute(sql, args).fetchall()


def get_category(db, category_id: int):
    return db.execute("SELECT * FROM categories WHERE id = ?", (category_id,)).fetchone()


def add_category(db, name: str, kind: str) -> int:
    """Insert a category. Raises ValueError if the name is taken."""
    try:
        cur = db.execute(
            "INSERT INTO categories (name, kind) VALUES (?, ?)", (name.strip(), kind)
        )
    except sqlite3.IntegrityError:
        raise ValueError(f'A category named "{name.strip()}" already exists.')
    db.commit()
    return cur.lastrowid


def rename_category(db, category_id: int, name: str) -> None:
    try:
        db.execute(
            "UPDATE categories SET name = ? WHERE id = ?", (name.strip(), category_id)
        )
    except sqlite3.IntegrityError:
        raise ValueError(f'A category named "{name.strip()}" already exists.')
    db.commit()


def set_category_archived(db, category_id: int, archived: bool) -> None:
    db.execute(
        "UPDATE categories SET archived = ? WHERE id = ?", (int(archived), category_id)
    )
    db.commit()


def category_usage_counts(db) -> Dict[int, int]:
    rows = db.execute(
        "SELECT category_id, COUNT(*) AS n FROM transactions GROUP BY category_id"
    ).fetchall()
    return {r["category_id"]: r["n"] for r in rows}


# -------------------------------------------------------------- transactions

_TX_SELECT = """
    SELECT t.id, t.date, t.amount_cents, t.description, t.category_id,
           c.name AS category_name, c.kind AS kind
    FROM transactions t JOIN categories c ON c.id = t.category_id
"""


def list_transactions(
    db,
    month: Optional[str] = None,
    category_id: Optional[int] = None,
    kind: Optional[str] = None,
    limit: Optional[int] = None,
):
    sql = _TX_SELECT + " WHERE 1=1"
    args: list = []
    if month:
        sql += " AND substr(t.date, 1, 7) = ?"
        args.append(month)
    if category_id:
        sql += " AND t.category_id = ?"
        args.append(category_id)
    if kind:
        sql += " AND c.kind = ?"
        args.append(kind)
    sql += " ORDER BY t.date DESC, t.id DESC"
    if limit:
        sql += " LIMIT ?"
        args.append(limit)
    return db.execute(sql, args).fetchall()


def get_transaction(db, tx_id: int):
    return db.execute(_TX_SELECT + " WHERE t.id = ?", (tx_id,)).fetchone()


def add_transaction(db, date: str, amount_cents: int, category_id: int, description: str) -> int:
    cur = db.execute(
        "INSERT INTO transactions (date, amount_cents, category_id, description)"
        " VALUES (?, ?, ?, ?)",
        (date, amount_cents, category_id, description.strip()),
    )
    db.commit()
    return cur.lastrowid


def update_transaction(
    db, tx_id: int, date: str, amount_cents: int, category_id: int, description: str
) -> None:
    db.execute(
        "UPDATE transactions SET date = ?, amount_cents = ?, category_id = ?,"
        " description = ? WHERE id = ?",
        (date, amount_cents, category_id, description.strip(), tx_id),
    )
    db.commit()


def delete_transaction(db, tx_id: int) -> None:
    db.execute("DELETE FROM transactions WHERE id = ?", (tx_id,))
    db.commit()


# ------------------------------------------------------------------- budgets


def get_budgets(db, month: str) -> Dict[int, int]:
    rows = db.execute(
        "SELECT category_id, limit_cents FROM budgets WHERE month = ?", (month,)
    ).fetchall()
    return {r["category_id"]: r["limit_cents"] for r in rows}


def set_budget(db, category_id: int, month: str, limit_cents: Optional[int]) -> None:
    """Set a budget. limit_cents=None removes the budget for that month."""
    if limit_cents is None:
        db.execute(
            "DELETE FROM budgets WHERE category_id = ? AND month = ?", (category_id, month)
        )
    else:
        db.execute(
            "INSERT INTO budgets (category_id, month, limit_cents) VALUES (?, ?, ?)"
            " ON CONFLICT(category_id, month) DO UPDATE SET limit_cents = excluded.limit_cents",
            (category_id, month, limit_cents),
        )


def copy_budgets(db, from_month: str, to_month: str) -> int:
    """Copy budgets from one month to another. Existing entries in to_month are kept."""
    cur = db.execute(
        "INSERT OR IGNORE INTO budgets (category_id, month, limit_cents)"
        " SELECT b.category_id, ?, b.limit_cents FROM budgets b"
        " JOIN categories c ON c.id = b.category_id"
        " WHERE b.month = ? AND c.archived = 0",
        (to_month, from_month),
    )
    db.commit()
    return cur.rowcount


# ------------------------------------------------------------------- reports


def month_totals(db, month: str) -> Dict[str, int]:
    row = db.execute(
        "SELECT"
        " COALESCE(SUM(CASE WHEN c.kind = 'income' THEN t.amount_cents END), 0) AS income,"
        " COALESCE(SUM(CASE WHEN c.kind = 'expense' THEN t.amount_cents END), 0) AS expense"
        " FROM transactions t JOIN categories c ON c.id = t.category_id"
        " WHERE substr(t.date, 1, 7) = ?",
        (month,),
    ).fetchone()
    return {
        "income": row["income"],
        "expense": row["expense"],
        "net": row["income"] - row["expense"],
    }


def monthly_series(db, months: List[str]) -> List[Dict]:
    """Income/expense/net for each month in `months` (zero-filled)."""
    if not months:
        return []
    rows = db.execute(
        "SELECT substr(t.date, 1, 7) AS month,"
        " COALESCE(SUM(CASE WHEN c.kind = 'income' THEN t.amount_cents END), 0) AS income,"
        " COALESCE(SUM(CASE WHEN c.kind = 'expense' THEN t.amount_cents END), 0) AS expense"
        " FROM transactions t JOIN categories c ON c.id = t.category_id"
        " WHERE substr(t.date, 1, 7) BETWEEN ? AND ?"
        " GROUP BY month",
        (months[0], months[-1]),
    ).fetchall()
    by_month = {r["month"]: r for r in rows}
    out = []
    for m in months:
        r = by_month.get(m)
        income = r["income"] if r else 0
        expense = r["expense"] if r else 0
        out.append({"month": m, "income": income, "expense": expense, "net": income - expense})
    return out


def spending_by_category(db, month: str) -> List[Dict]:
    """Expense totals per category for a month, largest first (non-zero only)."""
    rows = db.execute(
        "SELECT c.id, c.name, SUM(t.amount_cents) AS spent"
        " FROM transactions t JOIN categories c ON c.id = t.category_id"
        " WHERE c.kind = 'expense' AND substr(t.date, 1, 7) = ?"
        " GROUP BY c.id ORDER BY spent DESC, c.name",
        (month,),
    ).fetchall()
    return [{"category_id": r["id"], "name": r["name"], "spent": r["spent"]} for r in rows]


def budget_vs_actual(db, month: str) -> List[Dict]:
    """One row per expense category that has a budget or spending this month.

    Archived categories are included only if they have activity in the month.
    """
    budgets = get_budgets(db, month)
    spent = {r["category_id"]: r["spent"] for r in spending_by_category(db, month)}
    rows = []
    for c in list_categories(db, kind="expense", include_archived=True):
        limit = budgets.get(c["id"])
        actual = spent.get(c["id"], 0)
        if limit is None and actual == 0:
            continue
        pct = None
        if limit:
            pct = actual * 100.0 / limit
        elif limit == 0 and actual > 0:
            pct = float("inf")
        rows.append(
            {
                "category_id": c["id"],
                "name": c["name"],
                "budget": limit,
                "spent": actual,
                "remaining": (limit - actual) if limit is not None else None,
                "pct": pct,
                "status": _status(pct),
            }
        )
    # Budgeted categories first (most used first), then unbudgeted spending.
    rows.sort(key=lambda r: (r["budget"] is None, -(r["pct"] or 0), -r["spent"]))
    return rows


def _status(pct: Optional[float]) -> str:
    if pct is None:
        return "none"
    if pct > 100:
        return "over"
    if pct >= 80:
        return "warn"
    return "ok"


def previous_month_has_budgets(db, month: str) -> bool:
    return bool(get_budgets(db, shift_month(month, -1)))
