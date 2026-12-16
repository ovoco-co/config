"""The layer of each unit of the CMDB module, and the check that keeps imports pointing down.

The check is kit-core's, which cm-kit runs on its own table too (Phase 10, step 10.1). Each
noun's `run` and `handlers` are units of their own at layer 4, so a verb may use other nouns
while the noun's library code stays at its own layer. `ALLOWED` held the pairs of units that
imported each other when the check began; Phase 10 untangled them, and it is empty: a pair
added to it is a cycle let back in.
"""

from pathlib import Path

from kitcore import layers as layer_check

LAYERS: dict[str, int] = {
    "__init__": 0,
    "arguments": 0,
    "database": 0,
    "layers": 0,
    "model": 0,
    "names": 0,
    "report": 0,
    "settings": 0,
    "records": 1,
    "tables": 1,
    "sets": 2,
    "workbooks": 2,
    "access": 3,
    "exchange": 3,
    "model_upgrade": 3,
    "schema": 3,
    "sources": 3,
    "start": 3,
    "uaf_mapping": 3,
    "attest": 4,
    "batch": 4,
    "library": 4,
    "trial": 4,
    "cli": 5,
}

NAMES: dict[int, str] = {
    0: "core: names, the model, settings, the database and reports",
    1: "the records in their files, and the tables in SQL Server",
    2: "the record sets in SQL Server, and the workbooks with their attestation",
    3: "what's made of the records: sources, schema, exchange, access, trials, batches",
    4: "the verbs' orchestration",
    5: "the command line",
}

# The pairs of units that import each other or upward today, to be untangled by Phase 10.
ALLOWED: frozenset[tuple[str, str]] = frozenset()

# The modules of each noun's subpackage that run its verbs: units of their own, at layer 4.
ORCHESTRATION = frozenset({"run", "handlers"})


def check(package: Path) -> list[str]:
    """Return each fault of the CMDB module's layers, for the gate's layers step."""
    return layer_check.check(
        package, LAYERS, NAMES, "cmdbkit/layers.py", ALLOWED, (ORCHESTRATION, 4)
    )
