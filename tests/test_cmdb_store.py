"""The CMDB module's reads behind a protocol: a write's plan computed against the in-memory fake."""

from typing import Any

import pytest

pytest.importorskip("cmdbkit")
from cmdbkit import model, settings, start  # noqa: E402
from cmdbkit.records import files  # noqa: E402
from cmdbkit.records import run as records  # noqa: E402
from cmdbkit.sets import store  # noqa: E402
from cmdbkit.tables import listing, plan  # noqa: E402

UAF = start.kit_places()[0] / "schema" / "uaf"


def test_a_database_lacking_the_plan_is_refused_before_its_rows_are_read() -> None:
    class Unread(store.MemoryReads):
        def held(self, found: plan.Plan) -> Any:
            raise AssertionError("the rows are read only once the plan is whole")

    reads = Unread(listings={plan.SCHEMA: listing.Listing()})
    found: Any = type("Found", (), {"database": "cmdb_test"})()
    with pytest.raises(settings.Refused, match="cmdb_test lacks .* statements of the table plan"):
        records.prepare(reads, found, model.load(UAF), files.Found())


def test_the_sql_server_reads_meet_the_protocol() -> None:
    reads: store.Reads = store.SqlServerReads(connection=None)
    memory: store.Reads = store.MemoryReads()
    assert callable(reads.listed)
    assert memory.cutover() is None
