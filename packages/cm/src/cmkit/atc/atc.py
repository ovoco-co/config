"""ATC's runs, read from the evidence store its store step writes."""

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from cmkit import checksum
from cmkit import settings as settings_module
from cmkit.atc import evidence
from cmkit.database import records
from cmkit.database.fact_rows import FactRows
from cmkit.errors import Failure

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
        evidence.clear(where)
        report.again += 1
    evidence.write(where, found, report.started)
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


def _move(facts: FactRows, run: dict[str, Any], where: str) -> None:
    """Give a run the store has under another folder its new folder, in each of its tables."""
    attempt = int(run.get("job_attempt") or 1)
    found = next(
        (
            r["folder"]
            for r in facts.rows("atc_run")
            if (r["project"], r["repository"], str(r["build_id"]))
            == (run["team_project"], run["source_repository"], str(run["build_id"]))
            and int(r["job_attempt"] or 1) == attempt
            and r["folder"] != where
        ),
        None,
    )
    if found is None:
        return
    for table in ("atc_run", *evidence.TABLES.values(), "atc_evidence"):
        facts.update(table, {"folder": found}, {"folder": where})


def _own_projects(settings: settings_module.Settings) -> set[str]:
    """Return the projects whose runs the workspace keeps: the app's and each repository's."""
    named = [*settings.projects(), *([settings.project] if settings.project else [])]
    return {p.lower() for p in named}


def _remove_others(own: set[str], dry_run: bool) -> int:
    """Remove the runs of another project an earlier collect stored, with their evidence."""
    session = records.current()
    folders = [
        str(r["folder"])
        for r in session.facts.rows("atc_run")
        if r["project"] is not None and str(r["project"]).lower() not in own
    ]
    if folders and not dry_run:
        for where in folders:
            for table in ("atc_run", *evidence.TABLES.values(), "atc_evidence"):
                session.facts.replace(table, [], {"folder": where})
        session.commit()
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
    session = records.current()
    facts = session.facts
    known = evidence.commit_ids()
    own = _own_projects(settings)
    if own:
        report.removed = _remove_others(own, dry_run)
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
        _move(facts, run, where)
        if facts.rows("atc_run", {"folder": where}):
            report.already += 1
        else:
            report.new += 1
            facts.add(
                "atc_run",
                [
                    {
                        "folder": where,
                        "repository": run["source_repository"],
                        "project": run["team_project"],
                        "definition_id": str(run.get("definition_id", "")),
                        "build_id": run["build_id"],
                        "job_attempt": int(run.get("job_attempt") or 1),
                        "branch": run["branch"],
                        "commit_hash": run["commit_hash"],
                        "job_status": run["job_status"],
                        "atc_version": version(str(run.get("atc_version") or "")),
                        "stored_at": str(body.get("stored_at") or ""),
                        "files": len(body["evidence"]["files"]),
                        "collected_at": at,
                    }
                ],
            )
        stored = bool(facts.rows("atc_evidence", {"folder": where}))
        if reload or not stored:
            _load(settings, path.parent, where, run["commit_hash"], report, stored, known)
        if dry_run:
            session.rollback()
        else:
            session.commit()
    if dry_run:
        return report
    counts = {
        "read": report.read,
        "new": report.new,
        "evidence": len(report.evidence),
        "again": report.again,
    }
    session.load_runs.record(LOADER, at, at, counts)
    session.commit()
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
    found = [
        (
            r["stored_at"],
            r["repository"],
            r["build_id"],
            r["branch"],
            r["commit_hash"],
            r["job_status"],
            r["atc_version"],
            r["files"],
            r["folder"],
        )
        for r in sorted(
            records.current().facts.rows("atc_run"),
            key=lambda r: (str(r["stored_at"] or ""), str(r["folder"])),
            reverse=True,
        )
    ]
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


def _by_storing(runs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Return the runs in the order they were stored, the folder breaking a tie."""
    return sorted(runs, key=lambda r: (str(r["stored_at"] or ""), str(r["folder"])))


def of_pull_requests() -> dict[int, str]:
    """Return each pull request's latest ATC result, by pull request id."""
    latest: dict[int, str] = {}
    for ref, status in (
        (r["branch"], r["job_status"])
        for r in _by_storing(records.current().facts.rows("atc_run"))
        if str(r["branch"]).casefold().startswith(PULL.casefold())
    ):
        number = str(ref).removeprefix(PULL).split("/")[0]
        if number.isdigit():
            latest[int(number)] = result(str(status))
    return latest


def of_commit(commit: str, branch_name: str, tag: str = "") -> tuple[str, str, str] | None:
    """Return the latest ATC run of a commit on a branch, or built from the tag where one is given.

    The run's result, build, and ATC version, or None where the store has no such run.
    """
    refs = [branch_name, f"refs/heads/{branch_name}", *([f"{TAGS}{tag}"] if tag else [])]
    found = [
        r
        for r in _by_storing(records.current().facts.rows("atc_run"))
        if r["commit_hash"] == commit and r["branch"] in refs
    ]
    if not found:
        return None
    newest = found[-1]
    return result(str(newest["job_status"])), str(newest["build_id"]), str(newest["atc_version"])
