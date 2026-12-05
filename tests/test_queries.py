import pytest

from app import queries as q
from conftest import cat_id


def test_default_categories_seeded(db):
    names = {c["name"] for c in q.list_categories(db)}
    assert {"Salary", "Groceries", "Housing"} <= names


def test_duplicate_category_rejected(db):
    with pytest.raises(ValueError):
        q.add_category(db, "groceries", "expense")  # case-insensitive


def test_month_totals_and_series(db):
    salary, groceries, rent = cat_id(db, "Salary"), cat_id(db, "Groceries"), cat_id(db, "Housing")
    q.add_transaction(db, "2026-03-01", 500000, salary, "pay")
    q.add_transaction(db, "2026-03-05", 12345, groceries, "")
    q.add_transaction(db, "2026-03-31", 150000, rent, "")
    q.add_transaction(db, "2026-04-01", 1000, groceries, "")  # other month
    assert q.month_totals(db, "2026-03") == {"income": 500000, "expense": 162345, "net": 337655}
    series = q.monthly_series(db, ["2026-02", "2026-03", "2026-04"])
    assert [s["net"] for s in series] == [0, 337655, -1000]


def test_spending_by_category_sorted(db):
    g, r = cat_id(db, "Groceries"), cat_id(db, "Housing")
    q.add_transaction(db, "2026-03-05", 100, g, "")
    q.add_transaction(db, "2026-03-06", 200, g, "")
    q.add_transaction(db, "2026-03-07", 1000, r, "")
    rows = q.spending_by_category(db, "2026-03")
    assert [(x["name"], x["spent"]) for x in rows] == [("Housing", 1000), ("Groceries", 300)]


def test_budget_vs_actual_status(db):
    g, d, h, e = (cat_id(db, n) for n in ("Groceries", "Dining Out", "Housing", "Entertainment"))
    for cid, limit in ((g, 10000), (d, 10000), (h, 10000)):
        q.set_budget(db, cid, "2026-03", limit)
    db.commit()
    q.add_transaction(db, "2026-03-02", 5000, g, "")    # 50% ok
    q.add_transaction(db, "2026-03-02", 9000, d, "")    # 90% warn
    q.add_transaction(db, "2026-03-02", 12000, h, "")   # 120% over
    q.add_transaction(db, "2026-03-02", 700, e, "")     # unbudgeted
    rows = {r["name"]: r for r in q.budget_vs_actual(db, "2026-03")}
    assert rows["Groceries"]["status"] == "ok" and rows["Groceries"]["remaining"] == 5000
    assert rows["Dining Out"]["status"] == "warn"
    assert rows["Housing"]["status"] == "over" and rows["Housing"]["remaining"] == -2000
    assert rows["Entertainment"]["budget"] is None and rows["Entertainment"]["status"] == "none"
    assert "Kids" not in rows  # no budget, no spending


def test_copy_budgets_keeps_existing(db):
    g, d = cat_id(db, "Groceries"), cat_id(db, "Dining Out")
    q.set_budget(db, g, "2026-03", 40000)
    q.set_budget(db, d, "2026-03", 10000)
    q.set_budget(db, d, "2026-04", 5000)
    db.commit()
    assert q.copy_budgets(db, "2026-03", "2026-04") == 1
    assert q.get_budgets(db, "2026-04") == {g: 40000, d: 5000}


def test_set_budget_none_removes(db):
    g = cat_id(db, "Groceries")
    q.set_budget(db, g, "2026-03", 100)
    q.set_budget(db, g, "2026-03", None)
    db.commit()
    assert q.get_budgets(db, "2026-03") == {}
