"""Load runs: the memory adapter keeps the contract."""

from collections.abc import Callable

import pytest
from contracts import load_runs as contract

from cmkit.database.load_runs import LoadRuns, MemoryLoadRuns


@pytest.mark.parametrize("check", contract.ALL, ids=lambda c: c.__name__)
def test_memory_keeps_the_contract(check: Callable[[LoadRuns], None]) -> None:
    check(MemoryLoadRuns())
