"""The CMDB's tables, planned from the shipped UAF model, made in a real database."""

from typing import Any

import pytest
from kitcore import sqlserver

pytest.importorskip("cmdbkit")
from cmdbkit import model, start  # noqa: E402
from cmdbkit.tables import compare, listing, plan  # noqa: E402

# the model the installed package ships, as a user's install finds it
UAF = start.kit_places()[0] / "schema" / "uaf"


def test_the_uaf_model_s_tables_are_made_and_then_lacking_none(connection: Any) -> None:
    found = plan.plan(model.load(UAF))
    statements = compare.lacking(found, listing.read(connection, plan.SCHEMA))
    assert statements
    sqlserver.run(connection, statements)
    assert compare.lacking(found, listing.read(connection, plan.SCHEMA)) == []
    assert compare.differences(found, listing.read(connection, plan.SCHEMA)) == []
