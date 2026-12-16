"""The fact rows, made from the records of the kit's export."""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from typing import Any

from cmkit.change.review import result as review_result
from cmkit.errors import Failure
from cmkit.warehouse.history import UNKNOWN, Version, natural, resolve, same
from cmkit.warehouse.source import Fact

Row = dict[str, Any]
ORIGIN = "observed"
PROVENANCE = ("evidence_origin", "observed_in_run")
JOINS = (("dim_site", "site"), ("dim_site_system", "system"), ("dim_product_version", "release"))


def number(file: str, field: str, value: str | None) -> int:
    """Return a field's whole number, refusing any other value."""
    try:
        return int(str(value))
    except ValueError as error:
        raise Failure(f"{file}: {field} {value} is not a whole number") from error


def amount(file: str, field: str, value: str | None) -> float | None:
    """Return a field's number, which may have a fraction, refusing any other value."""
    if value is None or value == "":
        return None
    try:
        return float(value)
    except ValueError as error:
        raise Failure(f"{file}: {field} {value} is not a number") from error


VALUES = (
    "iteration_path",
    "area_path",
    "story_points",
    "severity",
    "state_category",
    "title",
    "planned_increment",
    "change_type",
    "cause",
    "board_priority",
    "found_in_release",
    "duplicate_of",
)


def _values(record: Fact) -> Row:
    """Return the values the metrics count, from one revision's record."""
    found: Row = {name: record.get(name) or None for name in VALUES}
    found["story_points"] = amount("work_item.csv", "story_points", record.get("story_points"))
    duplicate = record.get("duplicate_of")
    found["duplicate_of"] = (
        number("work_item.csv", "duplicate_of", duplicate) if duplicate else None
    )
    return found


def releases(
    delivered: list[Fact], run: str, network: str | None = None, workspace: str | None = None
) -> list[Row]:
    """Return a row per work item with the earliest release that delivers it."""
    file = "work_item_release.csv"
    return [
        {
            "work_item_number": number(file, "work_item_id", record["work_item_id"]),
            "tag": record.get("tag"),
            "repository": record.get("repository"),
            "tagged_at": moment(file, "tagged_at", record.get("tagged_at")),
            "evidence_origin": ORIGIN,
            "observed_in_run": run,
            "network": network,
            "workspace": workspace,
        }
        for record in delivered
    ]


def revisions(
    work_items: list[Fact], run: str, network: str | None = None, workspace: str | None = None
) -> list[Row]:
    """Return a row per revision of a work item, with the values the metrics count."""
    rows = []
    for record in work_items:
        parent = record.get("parent_id")
        rows.append(
            {
                "work_item_number": number("work_item.csv", "id", record["id"]),
                "revision": number("work_item.csv", "rev", record["rev"]),
                "changed_at": moment("work_item.csv", "changed", record.get("changed")),
                "work_item_type": record.get("type"),
                "state": record.get("state"),
                "state_category": record.get("state_category") or None,
                "parent_number": number("work_item.csv", "parent_id", parent) if parent else None,
                **{k: v for k, v in _values(record).items() if k != "state_category"},
                "evidence_origin": ORIGIN,
                "observed_in_run": run,
                "network": network,
                "workspace": workspace,
            }
        )
    return sorted(rows, key=lambda row: (row["work_item_number"], row["revision"]))


def increment_of(path: str, increments: Mapping[str, str]) -> str | None:
    """Return the increment whose iteration path is the path or holds it, ignoring capitals."""
    folded = path.casefold()
    for name, held in increments.items():
        whole = held.casefold()
        if folded == whole or folded.startswith(whole + "\\"):
            return name
    return None


def iteration_records(
    iterations: list[Fact], increments: Mapping[str, str] | None = None
) -> list[Row]:
    """Return each iteration as its dimension's record: its path as Name, its days, its PI."""
    return [
        {
            "Name": record["path"],
            "start": day("iteration.csv", "start", record.get("start") or None),
            "finish": day("iteration.csv", "finish", record.get("finish") or None),
            "increment": increment_of(str(record["path"]), increments or {}),
        }
        for record in iterations
    ]


def atc_measures(
    runs: list[Fact],
    found: list[Fact],
    run: str,
    network: str | None = None,
    workspace: str | None = None,
) -> list[Row]:
    """Return a row per ATC run and measure, with the run's build and commit.

    Outcomes: a measure of a run the export does not list is left out.
    """
    by_folder = {str(r["folder"]): r for r in runs}
    rows = []
    for record in found:
        held = by_folder.get(str(record["folder"]))
        if held is None:
            continue
        rows.append(
            {
                "project": held.get("project"),
                "repository": held.get("repository") or "",
                "build_id": held.get("build_id") or "",
                "job_attempt": number("atc_run.csv", "job_attempt", held.get("job_attempt") or "1"),
                "branch": held.get("branch"),
                "commit_hash": held.get("commit_hash"),
                "kind": record.get("kind") or "",
                "part": record.get("part") or "",
                "measure": record.get("measure") or "",
                "value": amount("atc_measure.csv", "value", record.get("value")),
                "evidence_origin": ORIGIN,
                "observed_in_run": run,
                "network": network,
                "workspace": workspace,
            }
        )
    return rows


def pull_requests(
    found: list[Fact],
    votes: list[Fact],
    run: str,
    network: str | None = None,
    workspace: str | None = None,
) -> list[Row]:
    """Return a row per pull request with its review result and counts.

    Outcomes: the result is the peer review report's, from the votes; no person's name is kept.
    """
    cast: dict[int, list[tuple[str, int]]] = {}
    for vote in votes:
        pr = number("pull_request_vote.csv", "pull_request_id", vote.get("pull_request_id"))
        value = number("pull_request_vote.csv", "vote", vote.get("vote") or "0")
        cast.setdefault(pr, []).append((vote.get("reviewer") or "", value))
    rows = []
    for record in found:
        pr = number("pull_request.csv", "id", record.get("id"))
        approvals, rejections, review = review_result(
            record.get("created_by") or "", cast.get(pr, [])
        )
        rows.append(
            {
                "repository": record.get("repository") or "",
                "pull_request_number": pr,
                "target_branch": record.get("target_branch"),
                "status": record.get("status"),
                "opened_at": moment(
                    "pull_request.csv", "created_at", record.get("created_at") or None
                ),
                "completed_at": moment(
                    "pull_request.csv", "closed_at", record.get("closed_at") or None
                ),
                "review": review,
                "approvals": approvals,
                "rejections": rejections,
                "policy_bypassed": 1 if record.get("bypass_policy") in ("1", "True") else 0,
                "evidence_origin": ORIGIN,
                "observed_in_run": run,
                "network": network,
                "workspace": workspace,
            }
        )
    return rows


def atc_runs(
    found: list[Fact], run: str, network: str | None = None, workspace: str | None = None
) -> list[Row]:
    """Return a row per ATC run with its job status and the time its evidence was stored."""
    return [
        {
            "project": record.get("project"),
            "repository": record.get("repository") or "",
            "build_id": record.get("build_id") or "",
            "job_attempt": number("atc_run.csv", "job_attempt", record.get("job_attempt") or "1"),
            "branch": record.get("branch"),
            "commit_hash": record.get("commit_hash"),
            "job_status": record.get("job_status"),
            "stored_at": moment("atc_run.csv", "stored_at", record.get("stored_at") or None),
            "evidence_origin": ORIGIN,
            "observed_in_run": run,
            "network": network,
            "workspace": workspace,
        }
        for record in found
    ]


def tags(
    found: list[Fact], run: str, network: str | None = None, workspace: str | None = None
) -> list[Row]:
    """Return a row per tag, with no person's name."""
    return [
        {
            "tag": record.get("name") or "",
            "repository": record.get("repository"),
            "commit_hash": record.get("commit_id"),
            "tagged_at": moment("tag.csv", "tagged_at", record.get("tagged_at") or None),
            "evidence_origin": ORIGIN,
            "observed_in_run": run,
            "network": network,
            "workspace": workspace,
        }
        for record in found
    ]


def submissions(
    found: list[Fact], run: str, network: str | None = None, workspace: str | None = None
) -> list[Row]:
    """Return a row per submission of a deliverable, with its days and decision."""
    return [
        {
            "contract": record.get("contract") or "",
            "delivery_order": record.get("delivery_order") or "",
            "deliverable": record.get("deliverable") or "",
            "document": record.get("document") or None,
            "revision": record.get("revision") or None,
            "due": day("submission.csv", "due", record.get("due") or None),
            "submitted": day("submission.csv", "submitted", record.get("submitted") or None),
            "decision": record.get("decision") or None,
            "decided": day("submission.csv", "decided", record.get("decided") or None),
            "evidence_origin": ORIGIN,
            "observed_in_run": run,
            "network": network,
            "workspace": workspace,
        }
        for record in found
    ]


def _provenance(run: str, network: str | None, workspace: str | None) -> Row:
    return {
        "evidence_origin": ORIGIN,
        "observed_in_run": run,
        "network": network,
        "workspace": workspace,
    }


def release_scans(
    found: list[Fact], run: str, network: str | None = None, workspace: str | None = None
) -> list[Row]:
    """Return a row per release, scan tool, and category."""
    return [
        {
            "tag": record.get("tag") or "",
            "tool": record.get("tool") or "",
            "category": record.get("category") or "",
            "findings": number("release_scan.csv", "findings", record.get("findings") or "0"),
            "scanned_on": day("release_scan.csv", "scanned_on", record.get("scanned_on") or None),
            "source": record.get("source") or None,
            **_provenance(run, network, workspace),
        }
        for record in found
    ]


def design_findings(
    found: list[Fact], run: str, network: str | None = None, workspace: str | None = None
) -> list[Row]:
    """Return a row per database design finding of a release."""
    return [
        {
            "tag": record.get("tag") or "",
            "database": record.get("database") or None,
            "source": record.get("source") or None,
            "finding": record.get("finding") or "",
            "change": record.get("change") or None,
            "found_at": moment("design_finding.csv", "found_at", record.get("found_at") or None),
            **_provenance(run, network, workspace),
        }
        for record in found
    ]


def design_readings(
    found: list[Fact], run: str, network: str | None = None, workspace: str | None = None
) -> list[Row]:
    """Return a row per release, database, and side read, with its count of objects.

    Outcomes: the latest time any object of the reading was read.
    """
    counted: dict[tuple[str, str, str], list[datetime | None]] = {}
    for record in found:
        key = (record.get("release") or "", record.get("database") or "", record.get("side") or "")
        at = moment("design_object.csv", "read_at", record.get("read_at") or None)
        counted.setdefault(key, []).append(at)
    return [
        {
            "release": release,
            "database": database,
            "side": side,
            "objects": len(times),
            "read_at": max((t for t in times if t is not None), default=None),
            **_provenance(run, network, workspace),
        }
        for (release, database, side), times in sorted(counted.items())
    ]


def site_expected(
    found: list[Fact], run: str, network: str | None = None, workspace: str | None = None
) -> list[Row]:
    """Return a row per expected site system."""
    return [
        {
            "site": record.get("site") or "",
            "system": record.get("system") or "",
            "release": record.get("release") or None,
            "updates": record.get("updates") or None,
            **_provenance(run, network, workspace),
        }
        for record in found
    ]


def objectives(
    found: list[Fact], run: str, network: str | None = None, workspace: str | None = None
) -> list[Row]:
    """Return a row per PI objective and load."""
    file = "pi_objective.csv"
    return [
        {
            "increment": record.get("increment"),
            "area_path": record.get("area_path"),
            "objective": record.get("objective"),
            "committed": record.get("committed") == "1",
            "planned": number(file, "planned", record.get("planned")),
            "achieved": number(file, "achieved", record["achieved"])
            if record.get("achieved")
            else None,
            "loaded_at": moment(file, "loaded_at", record.get("loaded_at")),
            "evidence_origin": ORIGIN,
            "observed_in_run": run,
            "network": network,
            "workspace": workspace,
        }
        for record in found
    ]


def area_records(work_items: list[Fact]) -> list[Row]:
    """Return each area path the revisions name, once, as its dimension's record.

    Outcomes: two spellings that differ only in capitals or outer spaces are one area path,
    which the dimension keys by its natural key, under the spelling of the latest revision.
    """
    named: dict[str, str] = {}
    for r in work_items:
        if r.get("area_path"):
            path = str(r["area_path"])
            named.pop(natural(path), None)
            named[natural(path)] = path
    return [{"Name": path} for path in named.values()]


def _as_of(held: list[tuple[int, Row]], revision: int) -> Row:
    """Return the values of the latest revision at or before the one given, or none."""
    earlier = [values for rev, values in held if rev <= revision]
    return earlier[-1] if earlier else dict.fromkeys(VALUES)


def moment(file: str, field: str, value: str | None) -> datetime | None:
    """Return a time the kit wrote, in UTC with no zone, refusing any other value."""
    if value is None:
        return None
    try:
        found = datetime.fromisoformat(value)
    except ValueError as error:
        raise Failure(f"{file}: {field} {value} is not a time") from error
    return found.astimezone(UTC).replace(tzinfo=None) if found.tzinfo else found


def day(file: str, field: str, value: str | None) -> date | None:
    """Return a day the kit wrote, refusing any other value."""
    if value is None:
        return None
    try:
        return date.fromisoformat(value)
    except ValueError as error:
        raise Failure(f"{file}: {field} {value} is not a day") from error


def transitions(
    work_items: list[Fact],
    states: list[Fact],
    run: str,
    network: str | None = None,
    workspace: str | None = None,
) -> list[Row]:
    """Return a row per state change, its type and parent from its revision, the latest, or none.

    A work item's last row takes its latest revision's type and parent, so it gives the work item as
    it stands.
    """
    types: dict[tuple[int, int], str | None] = {}
    parents: dict[tuple[int, int], int | None] = {}
    latest: dict[int, tuple[int, str | None]] = {}
    latest_parent: dict[int, int | None] = {}
    values: dict[int, list[tuple[int, Row]]] = {}
    for record in work_items:
        item = number("work_item.csv", "id", record["id"])
        revision = number("work_item.csv", "rev", record["rev"])
        types[(item, revision)] = record["type"]
        values.setdefault(item, []).append((revision, _values(record)))
        parent = record.get("parent_id")
        parents[(item, revision)] = number("work_item.csv", "parent_id", parent) if parent else None
        if revision >= latest.get(item, (-1, None))[0]:
            latest[item] = (revision, record["type"])
            latest_parent[item] = parents[(item, revision)]
    for held in values.values():
        held.sort(key=lambda found: found[0])
    file = "work_item_state.csv"
    keyed = sorted(
        (
            (
                number(file, "work_item_id", s["work_item_id"]),
                number(file, "rev", s["rev"]),
                s,
            )
            for s in states
        ),
        key=lambda found: found[:2],
    )
    rows: list[Row] = []
    for item, revision, state in keyed:
        before = rows[-1] if rows and rows[-1]["work_item_number"] == item else None
        rows.append(
            {
                "work_item_number": item,
                "revision": revision,
                "work_item_type": types.get((item, revision), latest.get(item, (0, None))[1]),
                "from_state": before["to_state"] if before else None,
                "to_state": state["state"],
                "changed_at": moment(file, "changed_at", state["changed_at"]),
                "changed_by": state["changed_by"],
                "parent_number": parents.get((item, revision), latest_parent.get(item)),
                **_as_of(values.get(item, []), revision),
                "evidence_origin": ORIGIN,
                "observed_in_run": run,
                "network": network,
                "workspace": workspace,
            }
        )
    for index, row in enumerate(rows):
        item = row["work_item_number"]
        last = index + 1 == len(rows) or rows[index + 1]["work_item_number"] != item
        if last and item in latest:
            row["work_item_type"] = latest[item][1]
            row["parent_number"] = latest_parent[item]
    return rows


def installs(
    records: list[Fact],
    versions: dict[str, list[Version]],
    run: str,
    network: str | None = None,
    workspace: str | None = None,
) -> tuple[list[Row], list[str]]:
    """Return a row per install, each name joined by its day, and each name no row has."""
    rows, unknown = [], set()
    for record in records:
        installed = number("install.csv", "id", record["id"])
        on = day("install.csv", "date", record.get("date"))
        row: Row = {"install_number": installed}
        for dimension, named in JOINS:
            name = record.get(named)
            row[f"{dimension}_key"] = resolve(versions[dimension], name, on)
            if not (name or "").strip():
                unknown.add(f"install {installed} names no {named}")
            elif row[f"{dimension}_key"] == UNKNOWN:
                unknown.add(f"{dimension} has no {name}")
        row.update(
            {
                "site": record.get("site"),
                "site_system": record.get("system"),
                "release": record.get("release"),
                "updates": record.get("updates"),
                "media": record.get("media"),
                "installed_on": on,
                "installed_by": record.get("installed_by"),
                "case_name": record.get("case_name"),
                "evidence_origin": ORIGIN,
                "observed_in_run": run,
                "network": network,
                "workspace": workspace,
            }
        )
        rows.append(row)
    return sorted(rows, key=lambda r: r["install_number"]), sorted(unknown)


@dataclass
class Changes:
    """The fact rows a load adds, changes, and removes, and the count it leaves as they are."""

    added: list[Row] = field(default_factory=list)
    changed: list[Row] = field(default_factory=list)
    unchanged: int = 0
    # held rows of the export's network and workspace that the export no longer has
    removed: list[Row] = field(default_factory=list)


def changes(
    rows: list[Row], held: dict[tuple[Any, ...], Row], identity: tuple[str, ...]
) -> Changes:
    """Return the rows a table lacks and those that differ, the export aside, and the rest.

    Outcomes: identities match as the warehouse's unique index matches them, text in any capitals
    and with spaces at its end being one value; a row whose identity differs from a held row's
    only so is a change, which takes the row's spelling; rows of one identity are one, the last;
    a held row whose identity the export lacks is removed, since the export is the whole record.
    """
    found = Changes()
    by_key = {_folded(row[c] for c in identity): row for row in rows}
    held_by_key = {_folded(key): row for key, row in held.items()}
    for key, row in by_key.items():
        before = held_by_key.get(key)
        if before is None:
            found.added.append(row)
        elif all(same(row[c], before.get(c)) for c in row if c not in PROVENANCE):
            found.unchanged += 1
        else:
            found.changed.append(row)
    found.removed = [row for key, row in held_by_key.items() if key not in by_key]
    return found


def _folded(values: Iterable[Any]) -> tuple[Any, ...]:
    """Return an identity as the warehouse's unique index compares it.

    Outcomes: text without regard to capitals or to spaces at its end, as SQL Server's default
    collation compares nvarchar; spaces at its start still count.
    """
    return tuple(v.casefold().rstrip() if isinstance(v, str) else v for v in values)
