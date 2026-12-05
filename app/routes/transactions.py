import datetime as dt

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

from .. import queries as q
from ..db import get_db
from ..money import parse_amount
from ..months import parse_date, parse_month, shift_month

bp = Blueprint("transactions", __name__, url_prefix="/transactions")


def _validate(db, form):
    """Return (values, errors) from a submitted transaction form."""
    errors = []
    date = parse_date(form.get("date"))
    if not date:
        errors.append("Enter a valid date.")
    amount = parse_amount(form.get("amount", ""))
    if amount is None:
        errors.append("Enter an amount greater than zero, e.g. 42.50.")
    category = None
    try:
        category = q.get_category(db, int(form.get("category_id", "")))
    except ValueError:
        pass
    if category is None:
        errors.append("Choose a category.")
    values = {
        "date": date or form.get("date", ""),
        "amount": form.get("amount", ""),
        "category_id": category["id"] if category else None,
        "description": form.get("description", "")[:200],
    }
    return values, errors, amount


@bp.route("/")
def index():
    db = get_db()
    month = parse_month(request.args.get("month"))
    kind = request.args.get("kind") if request.args.get("kind") in ("income", "expense") else None
    category_id = request.args.get("category_id", type=int)
    rows = q.list_transactions(db, month=month, category_id=category_id, kind=kind)
    income = sum(r["amount_cents"] for r in rows if r["kind"] == "income")
    expense = sum(r["amount_cents"] for r in rows if r["kind"] == "expense")
    return render_template(
        "transactions.html",
        rows=rows,
        month=month,
        prev_month=shift_month(month, -1),
        next_month=shift_month(month, 1),
        kind=kind,
        category_id=category_id,
        categories=q.list_categories(db, include_archived=True),
        income=income,
        expense=expense,
    )


@bp.route("/new", methods=["GET", "POST"])
def new():
    db = get_db()
    if request.method == "POST":
        values, errors, amount = _validate(db, request.form)
        if not errors:
            q.add_transaction(
                db, values["date"], amount, values["category_id"], values["description"]
            )
            flash("Transaction added.", "success")
            if request.form.get("add_another"):
                return redirect(url_for(".new", date=values["date"]))
            return redirect(url_for(".index", month=values["date"][:7]))
        for e in errors:
            flash(e, "error")
    else:
        values = {
            "date": parse_date(request.args.get("date")) or dt.date.today().isoformat(),
            "amount": "",
            "category_id": request.args.get("category_id", type=int),
            "description": "",
        }
    return render_template(
        "transaction_form.html",
        values=values,
        categories=q.list_categories(db),
        tx=None,
    ), (400 if request.method == "POST" else 200)


@bp.route("/<int:tx_id>/edit", methods=["GET", "POST"])
def edit(tx_id):
    db = get_db()
    tx = q.get_transaction(db, tx_id)
    if tx is None:
        abort(404)
    if request.method == "POST":
        values, errors, amount = _validate(db, request.form)
        if not errors:
            q.update_transaction(
                db, tx_id, values["date"], amount, values["category_id"], values["description"]
            )
            flash("Transaction updated.", "success")
            return redirect(url_for(".index", month=values["date"][:7]))
        for e in errors:
            flash(e, "error")
        status = 400
    else:
        values = {
            "date": tx["date"],
            "amount": "{}.{:02d}".format(*divmod(tx["amount_cents"], 100)),
            "category_id": tx["category_id"],
            "description": tx["description"],
        }
        status = 200
    # Keep the transaction's current category selectable even if it is archived.
    categories = list(q.list_categories(db))
    if all(c["id"] != tx["category_id"] for c in categories):
        categories.append(q.get_category(db, tx["category_id"]))
    return render_template(
        "transaction_form.html", values=values, categories=categories, tx=tx
    ), status


@bp.route("/<int:tx_id>/delete", methods=["POST"])
def delete(tx_id):
    db = get_db()
    tx = q.get_transaction(db, tx_id)
    if tx is None:
        abort(404)
    q.delete_transaction(db, tx_id)
    flash("Transaction deleted.", "success")
    return redirect(url_for(".index", month=tx["date"][:7]))
