"""Helpers for working with 'YYYY-MM' month strings."""
import datetime as dt
import re
from typing import List, Optional

_MONTH_RE = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")


def current_month() -> str:
    return dt.date.today().strftime("%Y-%m")


def parse_month(value: Optional[str]) -> str:
    """Return value if it is a valid 'YYYY-MM', otherwise the current month."""
    if value and _MONTH_RE.match(value):
        return value
    return current_month()


def shift_month(month: str, delta: int) -> str:
    year, mon = int(month[:4]), int(month[5:7])
    index = year * 12 + (mon - 1) + delta
    return f"{index // 12:04d}-{index % 12 + 1:02d}"


def month_range(end_month: str, count: int) -> List[str]:
    """The `count` months ending with end_month, oldest first."""
    return [shift_month(end_month, -i) for i in range(count - 1, -1, -1)]


def month_label(month: str, short: bool = False) -> str:
    d = dt.date(int(month[:4]), int(month[5:7]), 1)
    return d.strftime("%b %Y" if short else "%B %Y")


def parse_date(value: Optional[str]) -> Optional[str]:
    """Return an ISO date string if value is a valid 'YYYY-MM-DD', else None."""
    if not value:
        return None
    try:
        return dt.date.fromisoformat(value.strip()).isoformat()
    except ValueError:
        return None
