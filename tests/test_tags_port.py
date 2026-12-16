"""The tag facts' in-memory adapter keeps the contract every adapter keeps."""

from collections.abc import Callable

import pytest
from contracts import tags as contract

from cmkit.database.tags import MemoryTags, Tags


@pytest.mark.parametrize("check", contract.ALL, ids=lambda c: c.__name__)
def test_memory_keeps_the_contract(check: Callable[[Tags], None]) -> None:
    check(MemoryTags())
