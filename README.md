# Household Budget

A small budgeting app that runs on your own computer. Track income and expenses, set monthly
budgets per category, and see where the money goes. No accounts, no cloud: your data is a single
SQLite file on your machine.

## Setup (once)

Requires Python 3.14+

```bash
cd ~/household-budget
python3.14 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

## Run

```bash
cd ~/household-budget
.venv/bin/python run.py
```

Then open <http://127.0.0.1:5000>. The server only listens on your own machine. Press `Ctrl+C` to stop it.

Options (environment variables):

| Variable | Purpose |
|---|---|
| `PORT=5050` | Use a different port |
| `BUDGET_DB=/path/to/file.db` | Use a different database file (handy for trying things out) |
| `FLASK_DEBUG=1` | Auto-reload on code changes, show detailed errors |

## Using it

- **Dashboard**: this month's income, spending, and what's left over, plus a progress bar per
  budgeted category (green under 80%, amber from 80% to 100%, red when over).
- **Transactions**: add, edit, or delete entries, and filter by month, type, or category.
  Whether an entry counts as income or spending depends on its category.
- **Budgets**: set a monthly limit per expense category. "Copy last month's budgets" fills
  in any empty categories from the previous month.
- **Reports**: income vs. spending over 6 or 12 months (or year to date), spending by category,
  and budget vs. actual. Tables under the charts show the exact numbers.
- **Categories**: add or rename categories. Archiving a category hides it from new entries and
  keeps its history.

## Your data & backups

Everything is stored in `instance/budget.db`. To back up, copy that file somewhere safe (with
the app stopped). To start fresh, stop the app and delete it. A new one is created on the next run.

## Development

```bash
.venv/bin/pytest          # run the tests
```

Layout:

```
app/
  __init__.py      app factory
  db.py            SQLite connection, schema setup, default categories
  schema.sql       tables: categories, transactions, budgets
  money.py         parse/format amounts (stored as integer cents)
  months.py        'YYYY-MM' helpers
  queries.py       all SQL
  routes/          one blueprint per page
  templates/       Jinja templates
  static/          style.css, charts.js, vendor/chart.umd.min.js (Chart.js 4.4.7, bundled for offline use)
tests/
run.py
```
