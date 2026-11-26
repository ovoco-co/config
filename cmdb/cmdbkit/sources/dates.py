"""Dates as the source files write them, read as days."""

import re
from datetime import date

MONTHS = {
    name: number
    for number, names in enumerate(
        [
            ("jan", "january"),
            ("feb", "february"),
            ("mar", "march"),
            ("apr", "april"),
            ("may",),
            ("jun", "june"),
            ("jul", "july"),
            ("aug", "august"),
            ("sep", "sept", "september"),
            ("oct", "october"),
            ("nov", "november"),
            ("dec", "december"),
        ],
        start=1,
    )
    for name in names
}
MONTH = r"([A-Za-z]{3,9})\.?"
FORMS = (
    (re.compile(r"\b(\d{4})[-/](\d{1,2})[-/](\d{1,2})\b"), ("y", "m", "d")),
    (re.compile(rf"\b(\d{{1,2}})[-/ ]{MONTH}[-/ ,]+(\d{{2,4}})\b"), ("d", "M", "y")),
    (re.compile(rf"\b{MONTH} (\d{{1,2}}),? (\d{{4}})\b"), ("M", "d", "y")),
    (re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{2,4})\b"), ("m", "d", "y")),
)


def day_of(parts: dict[str, str]) -> str | None:
    """Return the day the parts give, or none where they give no day."""
    month = MONTHS.get(parts["M"].lower()) if "M" in parts else int(parts["m"])
    if month is None:
        return None
    year = int(parts["y"])
    year += 2000 if year < 70 else 1900 if year < 100 else 0
    try:
        return date(year, month, int(parts["d"])).isoformat()
    except ValueError:
        return None


def days_in(text: str) -> list[str]:
    """Return each day the text writes, in any of the forms the files use."""
    found = []
    for pattern, order in FORMS:
        for match in pattern.finditer(text):
            day = day_of(dict(zip(order, match.groups(), strict=True)))
            if day:
                found.append(day)
    return found


def day(text: str) -> str | None:
    """Return the day a value writes where the whole value is one date, or none."""
    stripped = text.strip()
    for pattern, order in FORMS:
        match = pattern.fullmatch(stripped)
        if match:
            return day_of(dict(zip(order, match.groups(), strict=True)))
    return None
