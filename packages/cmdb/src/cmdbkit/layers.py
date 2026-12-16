"""The layer of each unit of the CMDB module, and the check that keeps imports pointing down.

The check is kit-core's, which cm-kit runs on its own table too (Phase 10, step 10.1). The CMDB
module was written before layers were, and some of its units import each other; `ALLOWED`
names those pairs, so the gate passes today and fails on any new one. Each pair leaves the
list as Phase 10 untangles it, and the gate fails where a pair no longer imports and is still
listed, so the list only shrinks.
"""

from pathlib import Path

from kitcore import layers as layer_check

LAYERS: dict[str, int] = {
    "__init__": 0,
    "commands": 0,
    "database": 0,
    "layers": 0,
    "library": 0,
    "model": 0,
    "names": 0,
    "report": 0,
    "settings": 0,
    "sets": 1,
    "tables": 1,
    "attest": 2,
    "records": 2,
    "workbooks": 2,
    "access": 3,
    "batch": 3,
    "exchange": 3,
    "model_upgrade": 3,
    "schema": 3,
    "sources": 3,
    "start": 3,
    "trial": 3,
    "uaf_mapping": 3,
    "attest_commands": 4,
    "batch_commands": 4,
    "library_commands": 4,
    "trial_commands": 4,
    "cli": 5,
}

NAMES: dict[int, str] = {
    0: "core: names, the model, settings, the database and reports",
    1: "the tables and the record sets in SQL Server",
    2: "the records, their attestation, and the workbooks",
    3: "what's made of the records: sources, schema, exchange, access, trials, batches",
    4: "the verbs' orchestration",
    5: "the command line",
}

# The pairs of units that import each other or upward today, to be untangled by Phase 10.
ALLOWED: frozenset[tuple[str, str]] = frozenset(
    {
        ("attest", "records"),
        ("attest", "workbooks"),
        ("records", "workbooks"),
        ("sets", "records"),
        ("sets", "tables"),
        ("workbooks", "sources"),
    }
)


def check(package: Path) -> list[str]:
    """Return each fault of the CMDB module's layers, for the gate's layers step."""
    return layer_check.check(package, LAYERS, NAMES, "cmdbkit/layers.py", ALLOWED)
