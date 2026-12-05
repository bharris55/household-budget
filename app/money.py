"""Money helpers. All amounts are stored as integer cents."""
import re
from typing import Optional

_AMOUNT_RE = re.compile(r"^\d+(\.\d{1,2})?$")


def parse_amount(text: str, allow_zero: bool = False) -> Optional[int]:
    """Parse user input like "12", "12.5", "$1,234.56" into cents.

    Returns None if the input is not a valid amount. Negative numbers are
    rejected; whether money comes in or goes out is decided by the category.
    """
    if text is None:
        return None
    cleaned = text.strip().replace(",", "").lstrip("$").strip()
    if not _AMOUNT_RE.match(cleaned):
        return None
    whole, _, frac = cleaned.partition(".")
    cents = int(whole) * 100 + int((frac + "00")[:2])
    if cents == 0 and not allow_zero:
        return None
    return cents


def format_cents(cents: int, signed: bool = False) -> str:
    """Format cents as "$1,234.56" (negative values as "-$1,234.56")."""
    cents = int(cents or 0)
    sign = "-" if cents < 0 else ("+" if signed and cents > 0 else "")
    dollars, rem = divmod(abs(cents), 100)
    return f"{sign}${dollars:,}.{rem:02d}"


def cents_to_input(cents: Optional[int]) -> str:
    """Format cents for an <input> value: 1234 -> "12.34", None -> ""."""
    if cents is None:
        return ""
    dollars, rem = divmod(int(cents), 100)
    return f"{dollars}.{rem:02d}"
