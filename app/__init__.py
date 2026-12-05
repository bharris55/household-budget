import os
import secrets
from pathlib import Path

from flask import Flask

from . import db
from .money import cents_to_input, format_cents
from .months import month_label


def _load_secret_key(instance_path: str) -> str:
    """Keep a random secret key in instance/ so flash messages survive restarts."""
    key_file = Path(instance_path) / "secret_key"
    if key_file.exists():
        return key_file.read_text().strip()
    key = secrets.token_hex(32)
    key_file.write_text(key)
    return key


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    os.makedirs(app.instance_path, exist_ok=True)

    app.config.update(
        DATABASE=os.environ.get("BUDGET_DB") or os.path.join(app.instance_path, "budget.db")
    )
    if test_config:
        app.config.update(test_config)
    if not app.config.get("SECRET_KEY"):
        app.config["SECRET_KEY"] = _load_secret_key(app.instance_path)

    db.init_app(app)
    with app.app_context():
        db.init_db()

    app.jinja_env.filters["money"] = format_cents
    app.jinja_env.filters["money_input"] = cents_to_input
    app.jinja_env.filters["month_label"] = month_label

    from .routes import budgets, categories, dashboard, reports, transactions

    app.register_blueprint(dashboard.bp)
    app.register_blueprint(transactions.bp)
    app.register_blueprint(categories.bp)
    app.register_blueprint(budgets.bp)
    app.register_blueprint(reports.bp)

    return app
