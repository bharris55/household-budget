from flask import Blueprint, render_template, request

from .. import queries as q
from ..db import get_db
from ..months import current_month, parse_month, shift_month

bp = Blueprint("dashboard", __name__)


@bp.route("/")
def index():
    db = get_db()
    month = parse_month(request.args.get("month"))
    progress = q.budget_vs_actual(db, month)
    budgeted = [r for r in progress if r["budget"] is not None]
    return render_template(
        "dashboard.html",
        month=month,
        prev_month=shift_month(month, -1),
        next_month=shift_month(month, 1),
        is_current=month == current_month(),
        totals=q.month_totals(db, month),
        budgeted=budgeted,
        unbudgeted=[r for r in progress if r["budget"] is None],
        total_budget=sum(r["budget"] for r in budgeted),
        total_budgeted_spent=sum(r["spent"] for r in budgeted),
        recent=q.list_transactions(db, month=month, limit=5),
    )
