"""The work item facts' in-memory adapter keeps the contract every adapter keeps."""

from collections.abc import Callable

import pytest
from contracts import work_items as contract

from cmkit.database.work_items import MemoryWorkItems, WorkItems, under


@pytest.mark.parametrize("check", contract.ALL, ids=lambda c: c.__name__)
def test_memory_keeps_the_contract(check: Callable[[WorkItems], None]) -> None:
    check(MemoryWorkItems())


def test_a_path_under_a_project_in_any_capitals() -> None:
    assert under(r"app\Sprint 1", "App") and under("APP", "app")
    assert not under("Application", "App") and not under(None, "App")
