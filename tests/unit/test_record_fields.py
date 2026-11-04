from typing import Any

from cmkit.record import fields


def test_the_fields_list_gives_a_picklists_allowed_values() -> None:
    found: list[dict[str, Any]] = [
        {"name": "Title", "referenceName": "System.Title"},
        {
            "name": "CR Type",
            "referenceName": "Custom.CRType",
            "allowedValues": ["DR Preventative", "ER Adaptive"],
        },
    ]
    assert fields.rows(found) == [
        {
            "Field": "CR Type",
            "Reference name": "Custom.CRType",
            "Allowed values": "DR Preventative; ER Adaptive",
        },
        {"Field": "Title", "Reference name": "System.Title", "Allowed values": ""},
    ]
