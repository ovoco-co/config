"""The CMDB's sheets, made from its records in a real CM database rather than from files."""

import os

import pytest
from cmdbkit import access, model, start
from cmdbkit.tables import compare, listing, plan
from kitcore import sqlserver
from kitcore.sqlserver import Place

UAF = start.kit_places()[0] / "schema" / "uaf"


@pytest.fixture
def connection(place: Place, database: str):  # type: ignore[no-untyped-def]
    found_plan = plan.plan(model.load(UAF))
    with sqlserver.connect(place, database, os.environ) as opened:
        sqlserver.run(opened, compare.lacking(found_plan, listing.read(opened, plan.SCHEMA)))
        yield opened


def test_an_interface_in_the_database_is_on_the_interfaces_sheet(connection: object) -> None:
    for name in ("Billing", "Ledger"):
        sqlserver.execute(connection, "INSERT INTO [cm].[software] ([name]) VALUES (%s);", (name,))
    sqlserver.execute(
        connection,
        "INSERT INTO [cm].[resource_interface] ([name], [from_component_id], [to_component_id])"
        " SELECT %s, a.[id], b.[id] FROM [cm].[software] a, [cm].[software] b"
        " WHERE a.[name] = %s AND b.[name] = %s;",
        ("Billing to Ledger", "Billing", "Ledger"),
    )
    made = access.sheets_of(connection, UAF, None)
    assert made["interfaces.csv"] == [
        {"Interface": "Billing to Ledger", "Side A": "Billing", "Side B": "Ledger"}
    ]
    assert set(made) == {
        "install-expected.csv",
        "services.csv",
        "interfaces.csv",
        "document-revisions.csv",
        "cdrls.csv",
        "release-values.csv",
    }


def test_an_empty_cmdb_gives_empty_sheets(connection: object) -> None:
    assert all(rows == [] for rows in access.sheets_of(connection, UAF, None).values())
