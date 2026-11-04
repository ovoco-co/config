"""The catalog rows of a CM database built from `cm.sql`, for the warehouse tests."""

import json
from pathlib import Path
from typing import Any

from cmkit.warehouse import catalog

CATALOG = Path(__file__).resolve().parents[1] / "fixtures" / "warehouse" / "catalog.json"


def catalog_rows() -> dict[str, list[list[Any]]]:
    """Return the rows the catalog queries read from that database, by query."""
    found: dict[str, list[list[Any]]] = json.loads(CATALOG.read_text(encoding="utf-8"))
    return found


def cm_listing() -> catalog.Listing:
    """Return the listing those rows state: the CM tables, their columns, keys, and indexes."""
    return catalog.listing_of(catalog_rows())
