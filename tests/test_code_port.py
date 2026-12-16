"""The code facts' in-memory adapter keeps the contract every adapter keeps."""

from collections.abc import Callable

import pytest
from contracts import code as contract

from cmkit.database.code import Code, MemoryCode


@pytest.mark.parametrize("check", contract.ALL, ids=lambda c: c.__name__)
def test_memory_keeps_the_contract(check: Callable[[Code], None]) -> None:
    check(MemoryCode())
