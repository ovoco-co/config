"""What a warehouse load reports: its counts, its lines, and its exit code."""

from cmkit.warehouse import facts, history

Counts = dict[str, dict[str, int]]
DRY_RUN = "Dry run: nothing written"


def dimension_counts(found: history.Changes) -> dict[str, int]:
    """Return a dimension's rows opened, closed, retired, and left unchanged."""
    return {
        "opened": len(found.opened),
        "closed": len(found.closed),
        "retired": len(found.retired),
        "unchanged": found.unchanged,
    }


def dimension_lines(result: Counts) -> list[str]:
    """Return a line per dimension with its counts."""
    return [
        f"{table}: {c['opened']} opened, {c['closed']} closed, {c['retired']} retired, "
        f"{c['unchanged']} unchanged"
        for table, c in result.items()
    ]


def dry_run_rows(
    table: str, key: str, found: history.Changes, current: dict[str, history.Row]
) -> list[str]:
    """Return a line per row a dimension load would open, close, and retire."""
    names = {row[key]: row["name"] for row in current.values()}
    lines = [f"{table}: open {row['name']}" for row in found.opened]
    lines += [f"{table}: close {names[k]}" for k in found.closed]
    return lines + [f"{table}: retire {names[k]}" for k in found.retired]


def control_message(result: Counts) -> str:
    """Return a load's counts as one message for the load control table."""
    return "; ".join(
        f"{table} " + ", ".join(f"{k} {v}" for k, v in counts.items())
        for table, counts in result.items()
    )


def fact_counts(read: int, found: facts.Changes) -> dict[str, int]:
    """Return a fact's rows read, added, changed, removed, and left unchanged."""
    return {
        "read": read,
        "added": len(found.added),
        "changed": len(found.changed),
        "removed": len(found.removed),
        "unchanged": found.unchanged,
    }


def fact_lines(
    result: Counts,
    unknown: list[str],
    not_loaded: list[str],
    dimensions: Counts | None = None,
    left: list[tuple[str, str]] | None = None,
) -> list[str]:
    """Return a line per fact, per Name no dimension has, per dimension, and the types left."""
    lines = [
        f"{table}: {c['read']} read, {c['added']} added, {c['changed']} changed, "
        f"{c['removed']} removed, {c['unchanged']} unchanged"
        for table, c in result.items()
    ]
    lines += [f"fact_install: {line}" for line in unknown]
    lines += dimension_lines(dimensions or {})
    lines += [
        f"{table}: left as it was, since the export has no {source} records"
        for table, source in left or []
    ]
    return lines + ([f"Not loaded: {', '.join(not_loaded)}"] if not_loaded else [])


def fact_dry_run_rows(table: str, found: facts.Changes, identity: tuple[str, ...]) -> list[str]:
    """Return a line per fact row a load would add and change, named by its identity."""

    def named(row: history.Row) -> str:
        return " ".join(str(row[c]) for c in identity)

    lines = [f"{table}: add {named(row)}" for row in found.added]
    lines += [f"{table}: change {named(row)}" for row in found.changed]
    return lines + [f"{table}: remove {named(row)}" for row in found.removed]


def code_of(unknown: list[str]) -> int:
    """Return 1 where a Name joined no dimension row, and 0 where every Name joined."""
    return 1 if unknown else 0
