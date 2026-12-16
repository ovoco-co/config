"""The remaining facts' in-memory adapter keeps the contract every adapter keeps."""

from collections.abc import Callable

import pytest
from contracts import fact_rows as contract

from cmkit.database.fact_rows import FactRows, MemoryFactRows


@pytest.mark.parametrize("check", contract.ALL, ids=lambda c: c.__name__)
def test_memory_keeps_the_contract(check: Callable[[FactRows], None]) -> None:
    check(MemoryFactRows())
