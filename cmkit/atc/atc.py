"""ATC's runs, read from the evidence store its store step writes."""

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from cmkit import checksum
from cmkit import settings as settings_module
from cmkit.atc import evidence
from cmkit.errors import Failure
from cmkit.store import store

LOADER = "collect"
RECORD = "run.json"
COLUMNS = ["Stored at", "Repository", "Build", "Branch", "Commit", "Result", "ATC version", "Files"]
PULL = "refs/pull/"
TAGS = "refs/tags/"
RESULTS = {"Succeeded": "passed", "SucceededWithIssues": "passed with issues"}


class Refused(Failure):
    """The evidence store cannot be read; the message says why."""


@dataclass
class RunEvidence:
    """The counts of one run's evidence, as the collect reports them."""

    folder: str
    written: dict[str, int]
    verification: dict[str, int]
    design: dict[str, int]
    design_only: int
    outside: int
    no_parent: int
    not_loaded: list[str]
    without_field: list[str]
    no_commit: int
    not_relative: int


@dataclass
class Collected:
    """What one collection of run records read and wrote."""

    started: str
    dry_run: bool
    read: int = 0
    new: int = 0
    already: int = 0
    reload: bool = False
    again: int = 0
    another: int = 0
    removed: int = 0
    skipped: list[str] = field(default_factory=list)
    without: list[str] = field(default_factory=list)
    refused: list[str] = field(default_factory=list)
    evidence: list[RunEvidence] = field(default_factory=list)

    def flagged(self) -> bool:
        """Return whether a file was no run record or a run's evidence was refused."""
        return bool(self.skipped or self.refused)


def version(text: str) -> str:
    """Return the version in a run record's version text, on one line.

    A record can have ATC's whole banner there. The version number in it is returned, or
    the text on one line, cut to forty characters, where it has no number.
    """
    found = re.findall(r"\d+\.\d+\.\d+[^\s]*", text)
    return found[-1] if found else " ".join(text.split())[:40]


def result(job_status: str) -> str:
    """Return a run's result from its job status: passed, passed with issues, or failed."""
    return RESULTS.get(job_status, "failed")


def branch(ref: str) -> str:
    """Return a run's branch as a person names it: the branch, or the pull request."""
    if ref.startswith(PULL):
        return f"pull request {ref.removeprefix(PULL).split('/')[0]}"
    if ref.startswith(TAGS):
        return f"tag {ref.removeprefix(TAGS)}"
    return ref.removeprefix("refs/heads/")


def _root(settings: settings_module.Settings) -> Path:
    if not settings.atc_evidence_store:
        raise settings_module.SettingMissing("Settings file names no atc.evidence_store")
    root = Path(settings.atc_evidence_store)
    root = root if root.is_absolute() else settings.folder / root
    if not root.is_dir():
        raise Refused(f"No folder: {root}")
    return root


def _run(path: Path) -> dict[str, Any] | None:
    try:
        body = json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, OSError):
        return None
    run = body.get("run") if isinstance(body, dict) else None
    evidence = body.get("evidence") if isinstance(body, dict) else None
    texts = ("team_project", "build_id", "source_repository", "branch", "commit_hash", "job_status")
    whole = (
        isinstance(run, dict)
        and isinstance(evidence, dict)
        and all(isinstance(run.get(name), str) for name in texts)
        and isinstance(evidence.get("files"), list)
    )
    return body if whole else None


def _load(
    db: Any,
    settings: settings_module.Settings,
    run: Path,
    where: str,
    commit: str,
    report: Collected,
    stored: bool,
    known: set[str],
) -> None:
    """Write a run's evidence and add its counts, its refusal, or its lack of a bundle file.

    For a run the store has evidence of, the rows written take the place of the stored ones,
    and a run that is refused or has no bundle file keeps the rows it had.
    """
    try:
        found = evidence.read(
            run, commit, settings.atc_specifications, settings.atc_sources_folders
        )
    except evidence.Refused as error:
        report.refused.append(f"{where}: {error}")
        return
    if found is None:
        report.without.append(where)
        return
    if stored:
        evidence.clear(db, where)
        report.again += 1
    evidence.write(db, where, found, report.started)
    report.evidence.append(
        RunEvidence(
            where,
            found.written(),
            found.verified,
            found.designed,
            found.design_only,
            found.outside,
            found.no_parent,
            found.not_loaded,
            found.without_field,
            evidence.lacking_commit(known, found),
            found.not_relative,
        )
    )


def _move(db: Any, run: dict[str, Any], where: str) -> None:
    """Give a run the store has under another folder its new folder, in each of its tables."""
    found = db.execute(
        "SELECT folder FROM atc_run WHERE project = ? AND repository = ? AND build_id = ?"
        " AND job_attempt = ? AND folder <> ?",
        (
            run["team_project"],
            run["source_repository"],
            run["build_id"],
            int(run.get("job_attempt") or 1),
            where,
        ),
    ).fetchone()
    if found is None:
        return
    for table in ("atc_run", *evidence.TABLES.values(), "atc_evidence"):
        db.execute(f"UPDATE {table} SET folder = ? WHERE folder = ?", (where, found[0]))


def _own_projects(settings: settings_module.Settings) -> set[str]:
    """Return the projects whose runs the workspace keeps: the app's and each repository's."""
    named = [*settings.projects(), *([settings.project] if settings.project else [])]
    return {p.lower() for p in named}


def _remove_others(db: Any, own: set[str], dry_run: bool) -> int:
    """Remove the runs of another project an earlier collect stored, with their evidence."""
    folders = [
        str(row[0])
        for row in db.execute("SELECT folder, project FROM atc_run")
        if row[1] is not None and str(row[1]).lower() not in own
    ]
    if folders and not dry_run:
        db.execute("BEGIN IMMEDIATE")
        for where in folders:
            for table in ("atc_run", *evidence.TABLES.values(), "atc_evidence"):
                db.execute(f"DELETE FROM {table} WHERE folder = ?", (where,))
        db.commit()
    return len(folders)


def collect(
    settings: settings_module.Settings, folder: Path, at: str, dry_run: bool, reload: bool = False
) -> Collected:
    """Write each run under the evidence store once: its run record, then its evidence.

    Outcomes per run record file: new; already loaded, by its folder or, under another folder,
    by its project, repository, build, and attempt, when it takes the new folder; another
    project's, counted and not written; skipped and named, for a file that is no run record.
    Outcomes per run's evidence: written, in the run's own transaction; named, for a run with
    no bundle file; refused and named, with none of it written. With reload,
    the evidence of a run the store has is read again and replaces that run's rows, in the
    same transaction, and the run is counted as read again.
    """
    root = _root(settings)
    report = Collected(at, dry_run, reload=reload)
    with store.connect(folder) as db:
        known = evidence.commit_ids(db)
        own = _own_projects(settings)
        if own:
            report.removed = _remove_others(db, own, dry_run)
        for path in sorted(root.rglob(RECORD)):
            where = path.parent.relative_to(root).as_posix()
            body = _run(path)
            if body is None:
                report.skipped.append(f"{where}/{RECORD}")
                continue
            run = body["run"]
            if own and run["team_project"].lower() not in own:
                report.another += 1
                continue
            report.read += 1
            db.execute("BEGIN IMMEDIATE")
            _move(db, run, where)
            if db.execute("SELECT 1 FROM atc_run WHERE folder = ?", (where,)).fetchone():
                report.already += 1
            else:
                report.new += 1
                db.execute(
                    "INSERT INTO atc_run VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (
                        where,
                        run["source_repository"],
                        run["team_project"],
                        str(run.get("definition_id", "")),
                        run["build_id"],
                        int(run.get("job_attempt") or 1),
                        run["branch"],
                        run["commit_hash"],
                        run["job_status"],
                        version(str(run.get("atc_version") or "")),
                        str(body.get("stored_at") or ""),
                        len(body["evidence"]["files"]),
                        at,
                    ),
                )
            stored = bool(
                db.execute("SELECT 1 FROM atc_evidence WHERE folder = ?", (where,)).fetchone()
            )
            if reload or not stored:
                _load(db, settings, path.parent, where, run["commit_hash"], report, stored, known)
            if dry_run:
                db.rollback()
            else:
                db.commit()
        if dry_run:
            return report
        counts = {
            "read": report.read,
            "new": report.new,
            "evidence": len(report.evidence),
            "again": report.again,
        }
        db.execute(
            "INSERT INTO load_run (loader, started, finished, counts, dry_run) VALUES (?,?,?,?,0)",
            (LOADER, at, at, json.dumps(counts)),
        )
        db.commit()
    return report


def _counts(counts: dict[str, int]) -> str:
    return ", ".join(f"{name} {count}" for name, count in counts.items())


def _run_text(run: RunEvidence) -> list[str]:
    return [
        f"Evidence of {run.folder}",
        f"  Written: {_counts(run.written)}",
        f"  Verification: {_counts(run.verification)}",
        f"  Design: {_counts(run.design)}",
        f"  Implementation records with a design element and no requirement: {run.design_only}",
        f"  Parents that name no listed specification: {run.outside}",
        f"  Requirements that name no parent: {run.no_parent}",
        f"  Export kinds not loaded: {', '.join(run.not_loaded) or 'none'}",
        "  Exports with no row that has a field the kit reads:"
        f" {', '.join(run.without_field) or 'none'}",
        f"  Rows whose commit the store does not have: {run.no_commit}",
        f"  Source paths not made relative: {run.not_relative}",
    ]


def text(report: Collected) -> str:
    """Render the collection report for a person."""
    lines = [f"Collect ATC runs, {report.started}"]
    if report.dry_run:
        lines.append("Dry run: nothing written")
    lines += [
        f"Read: {report.read}",
        f"New: {report.new}",
        f"Already loaded: {report.already}",
        *([f"Another project's: {report.another}"] if report.another else []),
        *([f"Another project's removed: {report.removed}"] if report.removed else []),
        *([f"Read again: {report.again}"] if report.reload else []),
        f"Skipped: {', '.join(report.skipped) or 'none'}",
    ]
    if report.without:
        lines.append(f"No bundle file: {', '.join(report.without)}")
    if report.refused:
        lines.append(f"Refused: {'; '.join(report.refused)}")
    for run in report.evidence:
        lines += _run_text(run)
    return "\n".join(lines)


def _evidence(root: Path, where: str) -> str:
    body = _run(root / where / RECORD)
    if body is None:
        return "missing"
    state = "intact"
    for entry in body["evidence"]["files"]:
        # A run a Windows agent stored before the additions wrote "/" names its files with "\".
        file = root / where / str(entry.get("path", "")).replace("\\", "/")
        if not file.is_file():
            return "missing"
        if checksum.of(file) != entry.get("sha256"):
            state = "altered"
    return state


def rows(settings: settings_module.Settings, folder: Path, verify: bool) -> list[dict[str, Any]]:
    """Return the ATC runs, newest first, with each run's evidence checked when asked."""
    with store.connect(folder) as db:
        found = db.execute(
            "SELECT stored_at, repository, build_id, branch, commit_hash, job_status,"
            " atc_version, files, folder FROM atc_run ORDER BY stored_at DESC, folder DESC"
        ).fetchall()
    root = _root(settings) if verify else None
    result_rows = []
    for stored, repository, build, ref, commit, status, version, files, where in found:
        row: dict[str, Any] = dict(
            zip(
                COLUMNS,
                (
                    stored,
                    repository,
                    build,
                    branch(ref),
                    str(commit)[:8],
                    result(status),
                    version,
                    files,
                ),
                strict=True,
            )
        )
        if root is not None:
            row["Evidence"] = _evidence(root, str(where))
        result_rows.append(row)
    return result_rows


def flagged(rows_: list[dict[str, Any]]) -> bool:
    """Return whether a run's evidence was checked and is not intact."""
    return any(row.get("Evidence", "intact") != "intact" for row in rows_)


def of_pull_requests(db: Any) -> dict[int, str]:
    """Return each pull request's latest ATC result, by pull request id."""
    latest: dict[int, str] = {}
    for ref, status in db.execute(
        "SELECT branch, job_status FROM atc_run WHERE branch LIKE ? ORDER BY stored_at, folder",
        (f"{PULL}%",),
    ):
        number = str(ref).removeprefix(PULL).split("/")[0]
        if number.isdigit():
            latest[int(number)] = result(str(status))
    return latest


def of_commit(db: Any, commit: str, branch_name: str, tag: str = "") -> tuple[str, str, str] | None:
    """Return the latest ATC run of a commit on a branch, or built from the tag where one is given.

    The run's result, build, and ATC version, or None where the store has no such run.
    """
    refs = [branch_name, f"refs/heads/{branch_name}", *([f"{TAGS}{tag}"] if tag else [])]
    marks = ",".join("?" * len(refs))
    found = db.execute(
        "SELECT job_status, build_id, atc_version FROM atc_run WHERE commit_hash = ?"
        f" AND branch IN ({marks}) ORDER BY stored_at DESC, folder DESC LIMIT 1",
        (commit, *refs),
    ).fetchone()
    return (result(str(found[0])), str(found[1]), str(found[2])) if found else None
