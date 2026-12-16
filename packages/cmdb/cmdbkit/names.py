"""Names of tables, columns, and keys, from the model's names."""

import re


def name_of(text: str) -> str:
    """Return a model name as a table or column name, in lower case with underscores."""
    split = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", text.strip())
    return re.sub(r"[^a-z0-9]+", "_", split.lower()).strip("_")


def quote(name: str) -> str:
    """Return a SQL Server name in brackets."""
    return "[" + name.replace("]", "]]") + "]"
