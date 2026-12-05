from flask import Blueprint, flash, redirect, render_template, request, url_for

from .. import queries as q
from ..db import get_db
from ..money import parse_amount
from ..months import parse_month, shift_month

bp = Blueprint("budgets", __name__, url_prefix="/budgets")


@bp.route("/")
def index():
    db = get_db()
    month = parse_month(request.args.get("month"))
    budgets = q.get_budgets(db, month)
    spent = {r["category_id"]: r["spent"] for r in q.spending_by_category(db, month)}
    categories = q.list_categories(db, kind="expense")
    total_budget = sum(budgets.get(c["id"], 0) for c in categories)
    return render_template(
        "budgets.html",
        month=month,
        prev_month=shift_month(month, -1),
        next_month=shift_month(month, 1),
        categories=categories,
        budgets=budgets,
        spent=spent,
        total_budget=total_budget,
        can_copy=q.previous_month_has_budgets(db, month),
    )


@bp.route("/", methods=["POST"])
def save():
    db = get_db()
    month = parse_month(request.form.get("month"))
    bad = []
    for c in q.list_categories(db, kind="expense"):
        raw = request.form.get(f"limit_{c['id']}", "").strip()
        if raw == "":
            q.set_budget(db, c["id"], month, None)
            continue
        cents = parse_amount(raw, allow_zero=True)
        if cents is None:
            bad.append(c["name"])
        else:
            q.set_budget(db, c["id"], month, cents)
    db.commit()
    if bad:
        flash("Couldn't read the amount for: " + ", ".join(bad) + ". Those were left unchanged.", "error")
    else:
        flash("Budgets saved.", "success")
    return redirect(url_for(".index", month=month))


@bp.route("/copy", methods=["POST"])
def copy():
    db = get_db()
    month = parse_month(request.form.get("month"))
    n = q.copy_budgets(db, shift_month(month, -1), month)
    flash(
        f"Copied {n} budget{'s' if n != 1 else ''} from last month." if n
        else "Nothing to copy. Every category already has a budget this month.",
        "success",
    )
    return redirect(url_for(".index", month=month))
