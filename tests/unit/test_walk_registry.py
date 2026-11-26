"""The walk's steps come from each module, in the manual's order the walk keeps."""

import pytest

from cmkit.errors import Failure
from cmkit.record import walk

MANUAL_ORDER = (
    "S1", "S2", "S3b", "S3", "S4", "S5", "S6", "S8", "S9", "S10", "S9b", "S11", "S7", "S15",
    "S13", "S14", "S16", "S17", "S18", "S19", "S20", "S21", "S22", "S23", "S23b", "S24", "S25",
    "S26", "S27", "S27b", "S28",
)  # fmt: skip


def test_the_walk_keeps_the_manual_s_order_of_step_keys() -> None:
    assert walk.ORDER == MANUAL_ORDER


def test_the_loaded_steps_are_each_step_once_in_the_manual_s_order() -> None:
    assert tuple(step.key for step in walk.all_steps()) == MANUAL_ORDER


def test_steps_given_out_of_order_are_put_in_the_manual_s_order() -> None:
    first, second = walk.all_steps()[:2]
    assert walk.ordered([second, first]) == [first, second]


def test_a_step_with_a_key_the_walk_does_not_know_is_refused() -> None:
    unknown = walk.all_steps()[0]
    unknown = type(unknown)("S99", unknown.page, unknown.kind, unknown.applies, unknown.check)
    with pytest.raises(Failure, match="S99"):
        walk.ordered([unknown])


def test_a_step_given_twice_is_refused() -> None:
    first = walk.all_steps()[0]
    with pytest.raises(Failure, match="S1"):
        walk.ordered([first, first])
