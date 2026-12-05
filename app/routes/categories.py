from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

from .. import queries as q
from ..db import get_db

bp = Blueprint("categories", __name__, url_prefix="/categories")


@bp.route("/")
def index():
    db = get_db()
    return render_template(
        "categories.html",
        categories=q.list_categories(db, include_archived=True),
        usage=q.category_usage_counts(db),
    )


@bp.route("/", methods=["POST"])
def create():
    db = get_db()
    name = request.form.get("name", "").strip()[:50]
    kind = request.form.get("kind")
    if not name:
        flash("Enter a category name.", "error")
    elif kind not in ("income", "expense"):
        flash("Choose income or expense.", "error")
    else:
        try:
            q.add_category(db, name, kind)
            flash(f'Added category "{name}".', "success")
        except ValueError as e:
            flash(str(e), "error")
    return redirect(url_for(".index"))


@bp.route("/<int:category_id>/rename", methods=["POST"])
def rename(category_id):
    db = get_db()
    if q.get_category(db, category_id) is None:
        abort(404)
    name = request.form.get("name", "").strip()[:50]
    if not name:
        flash("Category name can't be empty.", "error")
    else:
        try:
            q.rename_category(db, category_id, name)
            flash(f'Renamed to "{name}".', "success")
        except ValueError as e:
            flash(str(e), "error")
    return redirect(url_for(".index"))


@bp.route("/<int:category_id>/archive", methods=["POST"])
def archive(category_id):
    db = get_db()
    category = q.get_category(db, category_id)
    if category is None:
        abort(404)
    archived = request.form.get("archived") == "1"
    q.set_category_archived(db, category_id, archived)
    verb = "Archived" if archived else "Restored"
    flash(f'{verb} "{category["name"]}".', "success")
    return redirect(url_for(".index"))
