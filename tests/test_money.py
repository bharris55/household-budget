import pytest

from app.money import cents_to_input, format_cents, parse_amount
from app.months import month_range, parse_date, parse_month, shift_month


@pytest.mark.parametrize("text,cents", [
    ("12", 1200), ("12.5", 1250), ("12.50", 1250), ("0.01", 1),
    ("$1,234.56", 123456), (" 7.05 ", 705), ("$ 3", 300), ("0.10", 10),
])
def test_parse_amount_valid(text, cents):
    assert parse_amount(text) == cents


@pytest.mark.parametrize("text", ["", "abc", "-5", "1.234", "1.", ".5", "0", "0.00", "1e3", None, "12.3.4"])
def test_parse_amount_invalid(text):
    assert parse_amount(text) is None


def test_parse_amount_allow_zero():
    assert parse_amount("0", allow_zero=True) == 0


def test_format_cents():
    assert format_cents(0) == "$0.00"
    assert format_cents(5) == "$0.05"
    assert format_cents(123456) == "$1,234.56"
    assert format_cents(-2550) == "-$25.50"
    assert format_cents(100, signed=True) == "+$1.00"
    assert format_cents(None) == "$0.00"


def test_cents_to_input():
    assert cents_to_input(None) == ""
    assert cents_to_input(1205) == "12.05"
    assert cents_to_input(0) == "0.00"


def test_months():
    assert shift_month("2026-01", -1) == "2025-12"
    assert shift_month("2026-12", 1) == "2027-01"
    assert shift_month("2026-05", -17) == "2024-12"
    assert month_range("2026-02", 3) == ["2025-12", "2026-01", "2026-02"]
    assert parse_month("2026-13") != "2026-13"
    assert parse_month("2026-07") == "2026-07"
    assert parse_date("2026-02-30") is None
    assert parse_date("2026-02-28") == "2026-02-28"
