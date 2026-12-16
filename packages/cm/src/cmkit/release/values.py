"""The values of a release's Software Version Description, read from the CMDB."""

from cmkit.database import cmdb, records

PARTS = ("field", "component", "document", "supplied")

Value = tuple[str, str, str, str, str]


def of_release(tag: str) -> list[Value]:
    """Return the tag's values by part and name: part, name, value, detail, and its record.

    Outcomes: a row with no name, or a part other than field, component, document, or
    supplied, is left out.
    """
    found = [
        (
            cells["Part"].strip(),
            cells["Name"].strip(),
            cells["Value"].strip(),
            cells["Detail"].strip(),
            cells["Record"].strip(),
        )
        for cells in records.current().cmdb.sheet(cmdb.RELEASE_VALUES)
        if cells["Tag"].strip() == tag and cells["Name"].strip() and cells["Part"].strip() in PARTS
    ]
    return sorted(found)
