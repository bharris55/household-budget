import pytest

from app import queries as q
from conftest import cat_id


@pytest.mark.parametrize("path", [
    "/", "/?month=2026-03", "/transactions/", "/transactions/new", "/categories/",
    "/budgets/", "/reports/", "/reports/?range=12", "/reports/?range=ytd&month=2026-03",
    "/reports/data.json",
])
def test_pages_ok(client, path):
    assert client.get(path).status_code == 200


def test_add_transaction_flow(client, db):
    g = cat_id(db, "Groceries")
    resp = client.post("/transactions/new", data={
        "date": "2026-03-05", "amount": "$42.10", "category_id": str(g), "description": "Market run",
    })
    assert resp.status_code == 302 and "month=2026-03" in resp.headers["Location"]
    page = client.get("/transactions/?month=2026-03").get_data(as_text=True)
    assert "Market run" in page and "$42.10" in page


@pytest.mark.parametrize("data,msg", [
    ({"date": "2026-03-05", "amount": "-3", "category_id": "GROC"}, "amount greater than zero"),
    ({"date": "not-a-date", "amount": "3", "category_id": "GROC"}, "valid date"),
    ({"date": "2026-03-05", "amount": "3", "category_id": "9999"}, "Choose a category"),
])
def test_add_transaction_invalid(client, db, data, msg):
    data = dict(data)
    if data["category_id"] == "GROC":
        data["category_id"] = str(cat_id(db, "Groceries"))
    resp = client.post("/transactions/new", data=data)
    assert resp.status_code == 400
    assert msg in resp.get_data(as_text=True)
    assert q.list_transactions(db) == []


def test_edit_and_delete_transaction(client, db):
    g = cat_id(db, "Groceries")
    tx = q.add_transaction(db, "2026-03-05", 1000, g, "old")
    resp = client.post(f"/transactions/{tx}/edit", data={
        "date": "2026-04-01", "amount": "25", "category_id": str(g), "description": "new",
    })
    assert resp.status_code == 302
    row = q.get_transaction(db, tx)
    assert (row["date"], row["amount_cents"], row["description"]) == ("2026-04-01", 2500, "new")
    assert client.post(f"/transactions/{tx}/delete").status_code == 302
    assert q.get_transaction(db, tx) is None


def test_budgets_save_and_dashboard(client, db):
    g, h = cat_id(db, "Groceries"), cat_id(db, "Housing")
    q.add_transaction(db, "2026-03-05", 45000, g, "")
    resp = client.post("/budgets/", data={"month": "2026-03", f"limit_{g}": "400", f"limit_{h}": ""})
    assert resp.status_code == 302
    assert q.get_budgets(db, "2026-03") == {g: 40000}
    page = client.get("/?month=2026-03").get_data(as_text=True)
    assert "Over by $50.00" in page


def test_budget_copy(client, db):
    g = cat_id(db, "Groceries")
    q.set_budget(db, g, "2026-02", 30000)
    db.commit()
    client.post("/budgets/copy", data={"month": "2026-03"})
    assert q.get_budgets(db, "2026-03") == {g: 30000}


def test_category_add_rename_archive(client, db):
    client.post("/categories/", data={"name": "Pets", "kind": "expense"})
    pid = cat_id(db, "Pets")
    client.post(f"/categories/{pid}/rename", data={"name": "Pet care"})
    assert q.get_category(db, pid)["name"] == "Pet care"
    client.post(f"/categories/{pid}/archive", data={"archived": "1"})
    assert pid not in {c["id"] for c in q.list_categories(db)}
    assert ">Pet care</option>" not in client.get("/transactions/new").get_data(as_text=True)


def test_report_json(client, db):
    g, s = cat_id(db, "Groceries"), cat_id(db, "Salary")
    q.add_transaction(db, "2026-03-05", 2000, g, "")
    q.add_transaction(db, "2026-03-01", 10000, s, "")
    data = client.get("/reports/data.json?month=2026-03&range=6").get_json()
    assert len(data["trend"]) == 6
    assert data["trend"][-1] == {"month": "2026-03", "label": "Mar 2026", "income": 10000, "expense": 2000, "net": 8000}
    assert data["by_category"][0]["name"] == "Groceries"
    ytd = client.get("/reports/data.json?month=2026-03&range=ytd").get_json()
    assert [t["month"] for t in ytd["trend"]] == ["2026-01", "2026-02", "2026-03"]
