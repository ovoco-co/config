"""The statements that remove records a working set no longer states, on the shipped UAF model."""

import pytest

pytest.importorskip("cmdbkit")
from cmdbkit import model, start  # noqa: E402
from cmdbkit.records.held import Held  # noqa: E402
from cmdbkit.sets import remove  # noqa: E402
from cmdbkit.tables import plan  # noqa: E402

# the model the installed package ships, as a user's install finds it
UAF = start.kit_places()[0] / "schema" / "uaf"


@pytest.fixture(scope="module")
def uaf() -> tuple[model.Model, plan.Plan]:
    found = model.load(UAF)
    return found, plan.plan(found)


def _statements(
    uaf: tuple[model.Model, plan.Plan], removed: dict[str, dict[str, int]]
) -> list[str]:
    held = Held(ids=removed)
    unrecorded = {table: list(names) for table, names in removed.items()}
    return [text for text, _ in remove.statements(uaf[0], uaf[1], held, unrecorded)]


def test_removed_relationships_keep_the_references_of_their_identity(
    uaf: tuple[model.Model, plan.Plan],
) -> None:
    texts = _statements(uaf, {"actual_resource_relationship": {"r1": 1, "r2": 2}})
    cleared = [t for t in texts if t.startswith("UPDATE")]
    assert cleared == []
    assert any(t.startswith("DELETE FROM [cm].[actual_resource_relationship]") for t in texts)


def test_relationships_are_deleted_before_the_resources_they_name(
    uaf: tuple[model.Model, plan.Plan],
) -> None:
    texts = _statements(
        uaf,
        {"actual_resource_relationship": {"r1": 1}, "actual_resource": {"a": 10, "b": 11}},
    )
    relationship = "DELETE FROM [cm].[actual_resource_relationship] WHERE [id]"
    resource = "DELETE FROM [cm].[actual_resource] WHERE [id]"
    first = next(at for at, t in enumerate(texts) if t.startswith(relationship))
    assert first < next(at for at, t in enumerate(texts) if t.startswith(resource))


def test_a_reference_to_its_own_table_is_cleared_before_the_delete(
    uaf: tuple[model.Model, plan.Plan],
) -> None:
    texts = _statements(uaf, {"version": {"v1": 1, "v2": 2}})
    update = next(t for t in texts if t.startswith("UPDATE [cm].[version]"))
    assert "[previous_version_id] = NULL" in update
