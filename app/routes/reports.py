from flask import Blueprint, jsonify, render_template, request

from .. import queries as q
from ..db import get_db
from ..months import month_label, month_range, parse_month, shift_month

bp = Blueprint("reports", __name__, url_prefix="/reports")

RANGES = {"6": "Last 6 months", "12": "Last 12 months", "ytd": "Year to date"}


def _months_for(month: str, range_key: str):
    if range_key == "ytd":
        return month_range(month, int(month[5:7]))
    return month_range(month, int(range_key))


def _params():
    month = parse_month(request.args.get("month"))
    range_key = request.args.get("range", "6")
    if range_key not in RANGES:
        range_key = "6"
    return month, range_key


def build_report(db, month: str, range_key: str):
    months = _months_for(month, range_key)
    series = q.monthly_series(db, months)
    return {
        "month": month,
        "month_label": month_label(month),
        "range": range_key,
        "range_label": RANGES[range_key],
        "trend": [dict(s, label=month_label(s["month"], short=True)) for s in series],
        "by_category": q.spending_by_category(db, month),
        "budget_vs_actual": [
            {k: r[k] for k in ("name", "budget", "spent", "remaining", "status")}
            for r in q.budget_vs_actual(db, month)
            if r["budget"] is not None
        ],
        "range_totals": {
            "income": sum(s["income"] for s in series),
            "expense": sum(s["expense"] for s in series),
            "net": sum(s["net"] for s in series),
        },
    }


@bp.route("/")
def index():
    month, range_key = _params()
    report = build_report(get_db(), month, range_key)
    return render_template(
        "reports.html",
        report=report,
        month=month,
        prev_month=shift_month(month, -1),
        next_month=shift_month(month, 1),
        range_key=range_key,
        ranges=RANGES,
    )


@bp.route("/data.json")
def data():
    month, range_key = _params()
    return jsonify(build_report(get_db(), month, range_key))
