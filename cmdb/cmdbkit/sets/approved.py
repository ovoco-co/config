"""An approved baseline's members, kept from change by a working set."""

from typing import Any

Record = dict[str, Any]

BASELINE = "Baseline"
APPROVED = "Approved"
MEMBERS = ("components", "componentInstances", "documents", "requirementVersions")


def _members(record: Record) -> dict[str, set[str]]:
    return {f: {str(v).casefold() for v in record.get(f) or []} for f in MEMBERS}


def changed(held: dict[str, list[Record]], wanted: dict[str, list[Record]]) -> list[str]:
    """Return a line for each approved baseline whose members the working set changes.

    Outcomes: a baseline the database holds as Approved, whose lists of members differ in the
    working set, or which the working set lacks, gives a line; a member list in another order
    or other capitals gives none; a baseline not yet approved gives none.
    """
    after = {str(b["Name"]).casefold(): b for b in wanted.get(BASELINE, [])}
    lines = []
    for before in held.get(BASELINE, []):
        if before.get("status") != APPROVED:
            continue
        name = str(before["Name"])
        now = after.get(name.casefold())
        if now is None:
            lines.append(f"{name}: the working set removes the approved baseline")
            continue
        was, will = _members(before), _members(now)
        fields = [f for f in MEMBERS if was[f] != will[f]]
        if fields:
            lines.append(f"{name}: the working set changes {', '.join(fields)}")
    return lines


def refusal(lines: list[str]) -> str | None:
    """Return why the amend cannot run for the approved baselines it changes, or None."""
    if not lines:
        return None
    return (
        "An approved baseline's members do not change. Record a new baseline that supersedes "
        "it, with the change:\n" + "\n".join(lines)
    )
