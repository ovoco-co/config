"""The warehouse's tables: the dimensions read from one workspace's export keep their source."""

from cmkit.warehouse import plan


def _table(dimension: plan.Dimension) -> plan.Table:
    found = next(d for d in plan.FROM_EXPORT if d[0] == dimension)
    return plan.export_dimension_table(found[0], found[1], found[2], "cm")


def test_the_export_dimensions_are_scoped_by_network_and_workspace() -> None:
    assert all(dimension.scoped for dimension, _, _ in plan.FROM_EXPORT)


def test_an_export_dimension_keeps_one_current_row_per_source_and_name() -> None:
    for dimension, _, _ in plan.FROM_EXPORT:
        table = _table(dimension)
        assert {"network", "workspace"} <= {c.name for c in table.columns}
        current = next(i for i in table.indexes if i.name.endswith("__current"))
        assert current.columns == ("network", "workspace", "natural_key")
