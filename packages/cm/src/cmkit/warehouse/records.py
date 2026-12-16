"""The CM tables' rows as records, each reference given as the Name of the record it names."""

from typing import Any

from cmkit.warehouse.plan import Attribute, Dimension

Row = dict[str, Any]


def listed(
    attribute: Attribute, key: int, names: dict[str, dict[int, str]], links: dict[str, list[Row]]
) -> list[str]:
    """Return the Names a record's list names, in the order of their position, or none."""
    found = []
    for link in sorted(
        (r for r in links.get(attribute.source, []) if r["source_id"] == key),
        key=lambda r: r["position"],
    ):
        for column, target in attribute.targets:
            if link.get(column) is not None:
                found.append(names[target][link[column]])
    return found


def records_of(
    dimension: Dimension,
    rows: list[Row],
    names: dict[str, dict[int, str]],
    links: dict[str, list[Row]],
) -> list[Row]:
    """Return a dimension's records, from its CM table's rows and the Names they name."""
    found = []
    for row in rows:
        record: Row = {"Name": row["name"]}
        for attribute in dimension.attributes:
            if attribute.kind == "reference":
                filled = [(row[c], t) for c, t in attribute.targets if row.get(c) is not None]
                record[attribute.column] = names[filled[0][1]].get(filled[0][0]) if filled else None
            elif attribute.kind == "references":
                record[attribute.column] = listed(attribute, row["id"], names, links) or None
            else:
                record[attribute.column] = row.get(attribute.source)
        found.append(record)
    return found
