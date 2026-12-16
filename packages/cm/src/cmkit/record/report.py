"""The load report: what a loader read and wrote."""

import json
from dataclasses import asdict, dataclass, field


@dataclass
class Report:
    """What one load read, wrote, and found to flag."""

    loader: str
    started: str
    finished: str
    dry_run: bool
    read: dict[str, int] = field(default_factory=dict)
    new: dict[str, int] = field(default_factory=dict)
    parents_absent: list[int] = field(default_factory=list)
    absent_from_server: list[int] = field(default_factory=list)
    states_unlisted: list[str] = field(default_factory=list)
    duplicates_absent: list[int] = field(default_factory=list)

    def flagged(self) -> bool:
        """Return whether the report lists anything a person should look at."""
        return bool(
            self.parents_absent
            or self.absent_from_server
            or self.states_unlisted
            or self.duplicates_absent
        )


def _counts(counts: dict[str, int]) -> str:
    return ", ".join(f"{name} {count}" for name, count in counts.items()) or "none"


def _ids(ids: list[int]) -> str:
    return ", ".join(str(i) for i in ids) or "none"


def text(report: Report) -> str:
    """Render the report for a person."""
    lines = [f"Load {report.loader}, {report.started} to {report.finished}"]
    if report.dry_run:
        lines.append("Dry run: nothing written")
    lines += [
        f"Read: {_counts(report.read)}",
        f"New: {_counts(report.new)}",
        f"Parents absent from the store: {_ids(report.parents_absent)}",
        f"Absent from the server: {_ids(report.absent_from_server)}",
    ]
    if report.duplicates_absent:
        lines.append(
            f"Duplicates of work items absent from the store: {_ids(report.duplicates_absent)}"
        )
    if report.states_unlisted:
        lines.append(f"States the server no longer lists: {', '.join(report.states_unlisted)}")
    return "\n".join(lines)


def as_json(report: Report) -> str:
    """Render the report as JSON."""
    return json.dumps(asdict(report), indent=2)
