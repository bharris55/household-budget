import sqlite3
from pathlib import Path

import click
from flask import current_app, g

DEFAULT_CATEGORIES = [
    ("Salary", "income"),
    ("Other Income", "income"),
    ("Housing", "expense"),
    ("Utilities", "expense"),
    ("Groceries", "expense"),
    ("Dining Out", "expense"),
    ("Transportation", "expense"),
    ("Health", "expense"),
    ("Insurance", "expense"),
    ("Entertainment", "expense"),
    ("Shopping", "expense"),
    ("Kids", "expense"),
    ("Savings", "expense"),
    ("Other", "expense"),
]


def get_db():
    if "db" not in g:
        conn = sqlite3.connect(current_app.config["DATABASE"])
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        g.db = conn
    return g.db


def close_db(_exc=None):
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


def init_db():
    """Create tables and seed default categories if the table is empty."""
    db = get_db()
    schema = (Path(__file__).parent / "schema.sql").read_text()
    db.executescript(schema)
    (count,) = db.execute("SELECT COUNT(*) FROM categories").fetchone()
    if count == 0:
        db.executemany(
            "INSERT INTO categories (name, kind) VALUES (?, ?)", DEFAULT_CATEGORIES
        )
    db.commit()


@click.command("init-db")
def init_db_command():
    """Create the database tables (safe to run more than once)."""
    init_db()
    click.echo(f"Database ready at {current_app.config['DATABASE']}")


def init_app(app):
    app.teardown_appcontext(close_db)
    app.cli.add_command(init_db_command)
