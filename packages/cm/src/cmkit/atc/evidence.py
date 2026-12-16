"""The evidence of one ATC run, read from its bundle file and exports."""

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from cmkit import sheet
from cmkit.database import records as session_records
from cmkit.errors import Failure

BUNDLE = "warehouse-export-bundle.export.json"
VERSIONS = ("1",)
FACTS = {
    "branch": "the branch",
    "build_id": "the build",
    "pipeline_id": "the pipeline",
    "commit_hash": "the commit",
    "project": "the project",
    "team": "the team",
    "atc_version": "the ATC version",
}
READS = {
    "verification": (
        "requirement_id",
        "test_case_id",
        "test_procedure_id",
        "sub_case_id",
        "manual_verification",
        "test_result",
        "requirement_type",
    ),
    "design-elements-trace": ("requirement_id", "design_element_id", "status"),
    "test-results-summary": (
        "test_type",
        "name",
        "test_count",
        "passes",
        "failures",
        "disabled",
        "test_time_elapsed_sec",
    ),
    "implementation": (
        "requirement_id",
        "design_element_id",
        "source_path",
        "source_function",
        "implementation_start_line",
        "implementation_stop_line",
        "status",
        "missing_function_justification",
    ),
    "authorship": ("artifact_id", "artifact_type", "author_name", "commit_timestamp"),
    "requirements": (
        "requirement_id",
        "parent_requirement_ids",
        "requirement_type",
        "verification_method",
    ),
}
TABLES = {
    "verification links": "atc_verification",
    "design links": "atc_design",
    "test result totals": "atc_test_total",
    "source traces": "atc_source_trace",
    "implementations": "atc_implementation",
    "authorship": "atc_authorship",
    "requirement parents": "atc_requirement_parent",
    "measures": "atc_measure",
}
Records = list[dict[str, Any]]
# a row of a run's evidence, keyed by its table's column names
Row = dict[str, Any]


class Refused(Failure):
    """A run's evidence cannot be loaded; the message is the reason."""


@dataclass
class Evidence:
    """The rows of one run's evidence, by kind, with the counts the collect reports."""

    verification: list[Row] = field(default_factory=list)
    design: list[Row] = field(default_factory=list)
    totals: list[Row] = field(default_factory=list)
    traces: list[Row] = field(default_factory=list)
    implementations: list[Row] = field(default_factory=list)
    authorship: list[Row] = field(default_factory=list)
    parents: list[Row] = field(default_factory=list)
    measures: list[Row] = field(default_factory=list)
    verified: dict[str, int] = field(default_factory=dict)
    designed: dict[str, int] = field(default_factory=dict)
    design_only: int = 0
    outside: int = 0
    no_parent: int = 0
    not_loaded: list[str] = field(default_factory=list)
    not_relative: int = 0
    without_field: list[str] = field(default_factory=list)

    def by_kind(self) -> dict[str, list[Row]]:
        """Return the rows under the name the report gives each kind."""
        kinds = (
            self.verification,
            self.design,
            self.totals,
            self.traces,
            self.implementations,
            self.authorship,
            self.parents,
            self.measures,
        )
        return dict(zip(TABLES, kinds, strict=True))

    def written(self) -> dict[str, int]:
        """Return the count of rows of each kind."""
        return {name: len(rows) for name, rows in self.by_kind().items()}


def _text(value: Any) -> str:
    return "" if value is None else str(value).strip()


def _whole(value: Any) -> int:
    try:
        return int(value or 0)
    except (TypeError, ValueError):
        return 0


def kind(path: str, team: str) -> str:
    """Return an export file's kind: its name before the first full stop, without the team."""
    stem = path.replace("\\", "/").rsplit("/", 1)[-1].split(".")[0]
    return stem.removeprefix(f"{team}-") if team else stem


def specification(parent: str, specifications: dict[str, list[str]]) -> str:
    """Return the specification of a parent, or blank.

    Outcomes: the specification with the longest prefix the parent equals, or starts with
    before a dash, a space, or a full stop, without regard to capitals; blank when none fits.
    """
    name = sheet.key(parent)
    best = ("", "")
    for stated, prefixes in specifications.items():
        for prefix in (sheet.key(p) for p in prefixes):
            fits = name == prefix or name.startswith((f"{prefix}-", f"{prefix} ", f"{prefix}."))
            if prefix and fits and len(prefix) > len(best[0]):
                best = (prefix, stated)
    return best[1]


def relative(path: str, folders: list[str]) -> tuple[str, bool]:
    """Return a source path from the top of the repository, and whether it is.

    Outcomes: the part below the first sources folder the path starts with; the path with
    forward slashes and true, for a path that starts at no root; the path as written and false.
    """
    plain = path.replace("\\", "/")
    for folder in folders:
        root = folder.replace("\\", "/").rstrip("/") + "/"
        if plain.startswith(root):
            return plain[len(root) :], True
    rooted = plain.startswith("/") or plain[1:3] == ":/"
    return (path, False) if rooted else (plain, True)


def relation(requirement: str, status: str) -> str:
    """Return how a design record ties its design element to a requirement.

    Outcomes: orphan, for ATC's status of that name; derived, for no requirement and ATC's
    status populated; unpopulated, for no requirement otherwise; traced.
    """
    if status.upper() == "ORPHAN":
        return "orphan"
    if not requirement:
        return "derived" if status.upper() == "POPULATED" else "unpopulated"
    return "traced"


def bundle_of(run: Path) -> Path | None:
    """Return the bundle file under a run's folder, or None; raises Refused for two."""
    found = sorted(run.rglob(f"*{BUNDLE}"))
    if len(found) > 1:
        names = ", ".join(path.relative_to(run).as_posix() for path in found)
        raise Refused(f"more than one bundle file: {names}")
    return found[0] if found else None


def _bundle(run: Path, path: Path) -> dict[str, Any]:
    refusal = Refused(f"{path.relative_to(run).as_posix()} is not a bundle file")
    try:
        body = json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, OSError) as error:
        raise refusal from error
    whole = isinstance(body, list) and len(body) == 1 and isinstance(body[0], dict)
    if not whole or not isinstance(body[0].get("export_file_paths"), list):
        raise refusal
    record: dict[str, Any] = body[0]
    version = record.get("schema_version")
    if _text(version) not in VERSIONS:
        raise Refused(f"bundle format version {_text(version) or 'none'} is not one the kit reads")
    return record


def _exports(folder: Path, record: dict[str, Any]) -> dict[str, Records]:
    """Return the records of each export the bundle names, by the file's path."""
    read: dict[str, Records] = {}
    for name in (str(n) for n in record["export_file_paths"]):
        path = folder / name
        if not path.is_file():
            raise Refused(f"no export file {name}")
        try:
            body = json.loads(path.read_text(encoding="utf-8"))
        except (ValueError, OSError):
            body = None
        if not isinstance(body, list) or not all(isinstance(one, dict) for one in body):
            raise Refused(f"{name} is not a list of records")
        read[name] = body
    return read


def _agree(read: dict[str, Records]) -> None:
    """Raise Refused where the exports have no record or disagree about their run."""
    records = [record for body in read.values() for record in body]
    if not records:
        raise Refused("no export has a record")
    differing = [
        words
        for fact, words in FACTS.items()
        if len({str(r[fact]) for r in records if r.get(fact) is not None}) > 1
    ]
    if differing:
        raise Refused(f"the exports disagree on {', '.join(differing)}")


def _verification(found: Evidence, records: Records) -> None:
    counts = {
        "verified": 0,
        "requirements with no test case": 0,
        "tests with no requirement": 0,
        "records with no requirement and no test": 0,
    }
    for position, record in enumerate(records, start=1):
        result = record.get("test_result")
        ran: dict[str, Any] = result if isinstance(result, dict) else {}
        flags = record.get("flags")
        absent = isinstance(flags, dict) and flags.get("has_requirement") is False
        requirement = "" if absent else _text(record.get("requirement_id"))
        test_case = _text(record.get("test_case_id"))
        named = ".".join(t for t in (_text(ran.get("class_name")), _text(ran.get("name"))) if t)
        procedure = _text(record.get("test_procedure_id")) or named
        if requirement:
            counts["verified" if test_case else "requirements with no test case"] += 1
        elif test_case or procedure:
            counts["tests with no requirement"] += 1
        else:
            counts["records with no requirement and no test"] += 1
        found.verification.append(
            {
                "position": position,
                "requirement": requirement,
                "test_case": test_case,
                "procedure": procedure,
                "sub_case": _text(record.get("sub_case_id")),
                "by_hand": 1 if record.get("manual_verification") else 0,
                "result": _text(ran.get("result")),
                "status": _text(ran.get("status")),
                "test_type": _text(ran.get("test_type")),
                "environment": _text(ran.get("environment")),
                "result_time": _text(ran.get("timestamp")),
                "requirement_type": _text(record.get("requirement_type")),
            }
        )
    found.verified = counts


def _design(found: Evidence, records: Records) -> None:
    counts = {"traced": 0, "orphan": 0, "unpopulated": 0, "derived": 0}
    for position, record in enumerate(records, start=1):
        requirement = _text(record.get("requirement_id"))
        reads = relation(requirement, _text(record.get("status")))
        counts[reads] += 1
        found.design.append(
            {
                "position": position,
                "requirement": requirement,
                "design_element": _text(record.get("design_element_id")),
                "relation": reads,
            }
        )
    found.designed = counts


def _totals(found: Evidence, records: Records) -> None:
    kept: dict[tuple[str, str], Row] = {}
    for record in records:
        test_type = _text(record.get("test_type")) or "UNSPECIFIED"
        name = _text(record.get("name")) or test_type
        kept[(test_type, name)] = {
            "test_type": test_type,
            "name": name,
            "tests": _whole(record.get("test_count")),
            "passes": _whole(record.get("passes")),
            "failures": _whole(record.get("failures")),
            "disabled": _whole(record.get("disabled")),
            "seconds": _text(record.get("test_time_elapsed_sec")),
        }
    found.totals += [kept[key] for key in sorted(kept)]


def _beneath(key: str, children: dict[str, set[str]]) -> set[str]:
    """Return the requirements beneath one, through each level of its children."""
    reached: set[str] = set()
    waiting = [key]
    while waiting:
        for child in children.get(waiting.pop(), set()) - reached:
            reached.add(child)
            waiting.append(child)
    return reached - {key}


def _implementation(found: Evidence, records: Records, commit: str, folders: list[str]) -> None:
    """Add the source traces and each requirement's state, as ATC's own report counts it.

    A requirement is implemented when a record gives it a source file, or a requirement
    beneath it has one. A record ATC marks as an orphan names a requirement ATC did not
    find, so it is a source trace and no requirement's state.
    """
    states: dict[str, list[str]] = {}
    children: dict[str, set[str]] = {}
    for position, record in enumerate(records, start=1):
        requirement = _text(record.get("requirement_id"))
        element = _text(record.get("design_element_id"))
        if not requirement and not element:
            raise Refused(
                "an implementation record names neither a requirement nor a design element"
            )
        path = _text(record.get("source_path")) or _text(record.get("implementation_path"))
        orphan = _text(record.get("status")).upper() == "ORPHAN"
        if requirement and not orphan:
            key = sheet.key(requirement)
            state = states.setdefault(key, [requirement, "unimplemented", ""])
            state[1] = "implemented" if path else state[1]
            state[2] = state[2] or _text(record.get("missing_function_justification"))
            stated = record.get("child_requirement_ids")
            beneath = stated if isinstance(stated, list) else []
            children.setdefault(key, set()).update(sheet.key(_text(c)) for c in beneath)
        elif not requirement and not path:
            found.design_only += 1
        if not path:
            continue
        file, shortened = relative(path, folders)
        found.not_relative += 0 if shortened else 1
        found.traces.append(
            {
                "position": position,
                "requirement": requirement,
                "design_element": element,
                "file": file,
                "function": _text(record.get("source_function")),
                "start_line": _whole(record.get("implementation_start_line")),
                "stop_line": _whole(record.get("implementation_stop_line")),
                "status": _text(record.get("status")),
                "commit_hash": _text(record.get("commit_hash")) or commit,
            }
        )
    coded = {key for key, state in states.items() if state[1] == "implemented"}
    for key, (name, _, reason) in states.items():
        implemented = key in coded or bool(_beneath(key, children) & coded)
        found.implementations.append(
            {
                "requirement": name,
                "state": "implemented" if implemented else "unimplemented",
                "reason": "" if implemented else reason,
            }
        )


def _authorship(found: Evidence, records: Records, commit: str) -> None:
    for position, record in enumerate(records, start=1):
        found.authorship.append(
            {
                "position": position,
                "artifact": _text(record.get("artifact_id")),
                "kind": _text(record.get("artifact_type")),
                "author": _text(record.get("author_name")),
                "authored_at": _text(record.get("commit_timestamp")),
                "commit_hash": _text(record.get("commit_hash")) or commit,
            }
        )


def _parents(found: Evidence, records: Records, specifications: dict[str, list[str]]) -> None:
    kept: dict[tuple[str, str], Row] = {}
    for record in records:
        requirement = _text(record.get("requirement_id"))
        if not requirement:
            continue
        stated = record.get("parent_requirement_ids")
        parents = [_text(p) for p in stated] if isinstance(stated, list) else []
        for parent in [p for p in parents if p] or [""]:
            belongs = specification(parent, specifications) if parent else ""
            kept.setdefault(
                (sheet.key(requirement), sheet.key(parent)),
                {
                    "requirement": requirement,
                    "parent": parent,
                    "level": _text(record.get("requirement_type")),
                    "verification_method": _text(record.get("verification_method")),
                    "specification": belongs,
                },
            )
    found.parents += list(kept.values())
    found.outside = sum(1 for row in found.parents if row["parent"] and not row["specification"])
    found.no_parent = sum(1 for row in found.parents if not row["parent"])


def read(
    run: Path, commit: str, specifications: dict[str, list[str]], folders: list[str]
) -> Evidence | None:
    """Return the rows of a run's evidence, read from its bundle file and exports.

    Outcomes: None for a run with no bundle file; the rows of each kind with their counts;
    Refused, with the reason, for two bundle files, a file that is no bundle, a format
    version the kit does not read, an export that is absent or is no list of records,
    exports with no record or that disagree about their run, and an implementation record
    that names neither a requirement nor a design element.
    """
    path = bundle_of(run)
    if path is None:
        return None
    record = _bundle(run, path)
    read_ = _exports(path.parent, record)
    _agree(read_)
    found = Evidence()
    team = _text(record.get("team"))
    gathered: dict[str, Records] = {}
    for name, records in read_.items():
        gathered.setdefault(kind(name, team), []).extend(records)
    found.not_loaded = sorted(k for k in gathered if k not in READS and k not in MEASURED)
    found.without_field = [
        f"{name}: {key}"
        for name, keys in READS.items()
        for key in keys
        if gathered.get(name) and not any(key in r for r in gathered[name])
    ]
    _verification(found, gathered.get("verification", []))
    _design(found, gathered.get("design-elements-trace", []))
    _totals(found, gathered.get("test-results-summary", []))
    _implementation(found, gathered.get("implementation", []), commit, folders)
    _authorship(found, gathered.get("authorship", []), commit)
    _parents(found, gathered.get("requirements", []), specifications)
    found.measures = measures(gathered)
    return found


MEASURED = (
    "code-coverage-summary",
    "traceability-summary",
    "calculate-artifact-volatility-summary",
    "quality-gates",
)
NOT_MEASURES = (*FACTS, "export_type", "timestamp", "is_protected_branch", "name", "test_type")


def _numbers(value: Any, path: str) -> list[tuple[str, float]]:
    """Return the numeric leaves under a value, by their dotted path; a flag reads 1 or 0."""
    if isinstance(value, dict):
        return [found for key, inner in value.items() for found in _numbers(inner, f"{path}{key}.")]
    if isinstance(value, bool):
        return [(path.rstrip("."), 1.0 if value else 0.0)]
    if isinstance(value, int | float):
        return [(path.rstrip("."), float(value))]
    return []


def measures(gathered: dict[str, Records]) -> list[Row]:
    """Return the measures of a run's summary exports: kind, part, measure, and value.

    Outcomes: each numeric field of each record of a measured kind, named by its path, the
    run's identity fields left out; a record whose name or test type differs from the project
    and from ALL keeps it as the part; a kind the run lacks gives no measure.
    """
    found: list[Row] = []
    for kind_ in MEASURED:
        for record in gathered.get(kind_, []):
            named = _text(record.get("name") or record.get("test_type"))
            part = "" if named in ("", "ALL", _text(record.get("project"))) else named
            kept = {k: v for k, v in record.items() if k not in NOT_MEASURES}
            found += [
                {"kind": kind_, "part": part, "measure": measure, "value": value}
                for measure, value in _numbers(kept, "")
            ]
    return sorted(found, key=lambda row: (row["kind"], row["part"], row["measure"], row["value"]))


def commit_ids(db: Any) -> set[str]:
    """Return the id of each commit the code facts keep."""
    return {c.id for c in session_records.current().code.commits()}


def lacking_commit(known: set[str], found: Evidence) -> int:
    """Return the count of a run's rows that name a commit not among the store's commits."""
    return sum(
        1 for row in [*found.traces, *found.authorship] if str(row["commit_hash"]) not in known
    )


def clear(db: Any, where: str) -> None:
    """Delete a run's evidence rows, and the mark that says the run is loaded."""
    for table in (*TABLES.values(), "atc_evidence"):
        db.execute(f"DELETE FROM {table} WHERE folder = ?", (where,))


def write(db: Any, where: str, found: Evidence, at: str) -> None:
    """Write a run's evidence rows, each with the run's folder, and mark the run as loaded.

    Outcomes: each row's values go into the columns its keys name; refused for a kind whose
    rows have different keys.
    """
    for name, rows in found.by_kind().items():
        if not rows:
            continue
        columns = list(rows[0])
        if any(list(row) != columns for row in rows):
            raise Refused(f"the {name} rows do not all name the same columns")
        named = ", ".join(["folder", *columns])
        marks = ",".join("?" * (len(columns) + 1))
        db.executemany(
            f"INSERT INTO {TABLES[name]} ({named}) VALUES ({marks})",
            [(where, *row.values()) for row in rows],
        )
    db.execute("INSERT INTO atc_evidence VALUES (?,?)", (where, at))
