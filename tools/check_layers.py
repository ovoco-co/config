"""Run the layer check of each package that states its layers: cm-kit's and the CMDB module's.

    python tools/check_layers.py

It prints each fault and exits 1 where there's one, for the gate (Phase 10, step 10.1).
"""

import sys
from pathlib import Path

from cmdbkit import layers as cmdb_layers

from cmkit import layers as cm_layers

PACKAGES = (
    ("cmkit", cm_layers.check, Path("packages/cm/src/cmkit")),
    ("cmdbkit", cmdb_layers.check, Path("packages/cmdb/src/cmdbkit")),
)


def main() -> int:
    """Check each package's layers; print the faults, or that each is ok."""
    found = 0
    for name, check, folder in PACKAGES:
        faults = check(folder)
        found += len(faults)
        print("\n".join(faults) if faults else f"{name} layers ok")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
