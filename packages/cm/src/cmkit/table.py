"""Print rows as an aligned table or as JSON."""

import json
import re
from typing import Any


def _cut(value: Any, limit: int | None) -> str:
    text = re.sub(r"[\r\n\t]+", " ", str(value))
    if limit is None or len(text) <= limit:
        return text
    return text[: limit - 3] + "..."


def render(
    rows: list[dict[str, Any]], as_json: bool = False, limits: dict[str, int] | None = None
) -> str:
    """Render rows as aligned columns with a header, or as JSON; limits cut a column's width."""
    if as_json:
        return json.dumps(rows, indent=2)
    if not rows:
        return "(no rows)"
    limits = limits or {}
    rows = [{c: _cut(v, limits.get(c)) for c, v in row.items()} for row in rows]
    columns = list(rows[0])
    widths = {c: max(len(c), *(len(str(r.get(c, ""))) for r in rows)) for c in columns}
    lines = ["  ".join(c.ljust(widths[c]) for c in columns).rstrip()]
    for row in rows:
        lines.append("  ".join(str(row.get(c, "")).ljust(widths[c]) for c in columns).rstrip())
    return "\n".join(lines)
