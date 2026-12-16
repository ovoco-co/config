"""A release's media, its scan results, and the decisions about it."""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from kitcore import account

from cmkit import gates, sheet
from cmkit import settings as settings_module
from cmkit.atc import atc
from cmkit.change import listing
from cmkit.database import records
from cmkit.database.release_decisions import ReleaseDecision
from cmkit.errors import Failure
from cmkit.release import baseline, history, sarif
from cmkit.transfer import manifest

SCAN_SHEET = ["Tool", "Category", "Findings", "Scanned On"]
SCAN_COLUMNS = ["Tool", "Category", "Findings", "Scanned on"]
MEDIA_COLUMNS = ["Item", "Size", "Hash"]
KINDS = ("promotion", "scan exception")


class Refused(Failure):
    """The command cannot go on; the message says why."""


@dataclass
class Loaded:
    """What one load of a scan sheet read and kept."""

    loader: str
    tag: str
    dry_run: bool
    read: int = 0
    kept: int = 0
    skipped: list[tuple[int, str]] = field(default_factory=list)
    written: bool = False

    def flagged(self) -> bool:
        """Return whether a row was skipped."""
        return bool(self.skipped)


def _known(tag: str) -> None:
    if not history.tag_row(tag, "name"):
        raise history.NoTag(f"Tag {tag} is not in the store; run cm record load tags")


def record_media(
    settings: settings_module.Settings,
    folder: Path,
    tag: str,
    media_folder: Path,
    at: str,
    dry_run: bool,
) -> list[dict[str, Any]]:
    """Record the files of a release's media with their hashes, in place of an earlier record."""
    _known(tag)
    found = manifest.items(media_folder)
    if not dry_run:
        session = records.current()
        session.facts.replace(
            "release_media",
            [
                {
                    "tag": tag,
                    "path": i["path"],
                    "size": i["size"],
                    "sha256": i["sha256"],
                    "recorded_at": at,
                }
                for i in found
            ],
            {"tag": tag},
        )
        session.commit()
    return found


def _media_rows(tag: str) -> list[dict[str, Any]]:
    """Return a release's recorded media files, by path."""
    found = records.current().facts.rows("release_media", {"tag": tag})
    return sorted(found, key=lambda r: str(r["path"]))


def recorded_at(folder: Path, tag: str) -> str | None:
    """Return when a release's media was recorded, or None where it has no record."""
    found = [str(r["recorded_at"]) for r in _media_rows(tag) if r["recorded_at"]]
    return max(found) if found else None


def media(folder: Path, tag: str) -> list[dict[str, Any]]:
    """Return the recorded media files of a release."""
    return [
        dict(zip(MEDIA_COLUMNS, (r["path"], r["size"], r["sha256"]), strict=True))
        for r in _media_rows(tag)
    ]


def verify(folder: Path, tag: str, copy: Path) -> list[dict[str, Any]]:
    """Compare a copy of the media with the recorded hashes; Refused when none is recorded."""
    recorded = media(folder, tag)
    if not recorded:
        raise Refused(f"No media is recorded for {tag}")
    if not copy.is_dir():
        raise Refused(f"No folder: {copy}")
    sent = [{"path": r["Item"], "size": r["Size"], "sha256": r["Hash"]} for r in recorded]
    return manifest.compare(sent, copy)


def load_scans(
    settings: settings_module.Settings,
    folder: Path,
    tag: str,
    path: Path | list[Path],
    at: str,
    dry_run: bool,
    day: str | None = None,
) -> Loaded:
    """Make the scan results of a release equal to the sheet or to a scanner's SARIF file.

    Outcomes: the release's scans replaced by the file's rows; nothing written for a sheet with
    a skipped row, so a finding left out by a typing fault cannot make a release read clear;
    sarif.Refused for a SARIF file the kit cannot count, and for a day given with a sheet.
    """
    paths = [path] if isinstance(path, Path) else path
    for given in paths:
        if not given.is_file():
            raise sheet.NoFile(f"No file: {given}")
    found = [p for p in paths if sarif.reads(p)]
    sheets = [p for p in paths if p not in found]
    if len(sheets) > 1:
        raise sarif.Refused("Give one sheet, with SARIF files or without them")
    if day is not None and not found:
        raise sarif.Refused("--scanned-on goes with a SARIF file; the sheet has its own column")
    rows = [(line, cells, "sheet") for p in sheets for line, cells in sheet.read(p, SCAN_SHEET)]
    if found:
        rows += [(line, cells, "sarif") for line, cells in sarif.rows(found, day)]
    report = Loaded("scans", tag, dry_run, read=len(rows))
    seen: dict[tuple[str, str], tuple[int, str]] = {}
    _known(tag)
    kept: list[dict[str, Any]] = []
    for line, cells, source in rows:
        blank = next((c for c in SCAN_SHEET if not cells[c]), None)
        fault = f"no {blank}" if blank else None
        if not fault and not sheet.whole(cells["Findings"]):
            fault = f"Findings {cells['Findings']} is not a whole number"
        fault = fault or sheet.bad_day(cells["Scanned On"])
        at_key = (sheet.key(cells["Tool"]), sheet.key(cells["Category"]))
        if not fault and at_key in seen:
            first, spelled = seen[at_key]
            fault = f"{spelled} is on line {first} already"
        if fault:
            report.skipped.append((line, fault))
            continue
        seen[at_key] = (line, f"{cells['Tool']} category {cells['Category']}")
        report.kept += 1
        kept.append(
            {
                "tag": tag,
                "tool": cells["Tool"],
                "category": cells["Category"],
                "findings": int(cells["Findings"]),
                "scanned_on": cells["Scanned On"],
                "source": source,
            }
        )
    if not rows:
        report.skipped.append((1, "the sheet has no rows"))
    report.written = not dry_run and not report.skipped
    if report.written:
        session = records.current()
        session.facts.replace("release_scan", kept, {"tag": tag})
        session.commit()
    return report


def scans(folder: Path, tag: str) -> list[dict[str, Any]]:
    """Return the scan results of a release, by tool and category."""
    found = sorted(
        records.current().facts.rows("release_scan", {"tag": tag}),
        key=lambda r: (str(r["tool"]), str(r["category"])),
    )
    return [
        dict(
            zip(
                SCAN_COLUMNS,
                (r["tool"], r["category"], r["findings"], r["scanned_on"]),
                strict=True,
            )
        )
        for r in found
    ]


def scan_state(
    rows: list[tuple[str, int, str]],
    blocking: list[str],
    exception_by: str,
    levels: list[str] | None = None,
) -> tuple[str, int]:
    """Return the state of a release's scans and the count of blocking findings.

    A sheet's row is judged by the blocking categories and a SARIF file's row by the blocking
    levels. Outcomes: not loaded; clear, with no finding that blocks; exception, with such
    findings and a recorded exception; blocked, with such findings and none. With no blocking
    category stated, every category blocks, and with no blocking level, every level.
    """
    if not rows:
        return "not loaded", 0
    stops = {
        "sheet": {sheet.key(c) for c in blocking},
        "sarif": {sheet.key(c) for c in levels or []},
    }

    def blocks(category: str, source: str) -> bool:
        named = stops["sarif" if source == "sarif" else "sheet"]
        return not named or sheet.key(category) in named

    count = sum(n for category, n, source in rows if blocks(category, source))
    if not count:
        return "clear", 0
    return ("exception" if exception_by else "blocked"), count


AFTER = {
    "not loaded": "load the scans with cm release scans",
    "clear": "no finding of {tag} blocks it",
}


def refusal(tag: str, reading: str) -> str:
    """Return why a release takes no scan exception, or blank where its findings block it.

    Outcomes: blank for blocked, and for exception, where the exception takes the place of the
    earlier one; for not loaded and clear, a message that says what the Scans row reads and
    what follows from it.
    """
    if reading not in AFTER:
        return ""
    return (
        f"The Scans row of {tag} reads {reading}; an exception is for a release whose scans"
        f" read blocked; {AFTER[reading].format(tag=tag)}"
    )


def require_blocked(settings: settings_module.Settings, folder: Path, tag: str) -> None:
    """Raise Refused, saying what the Scans row reads, unless the release's findings block it."""
    reading = str(status(settings, folder, tag)[0]["State"])
    why = refusal(tag, reading)
    if why:
        raise Refused(why)


def decide(
    settings: settings_module.Settings,
    folder: Path,
    tag: str,
    kind: str,
    by: str,
    text: str,
    at: str,
    dry_run: bool,
) -> None:
    """Record a named person's decision about a release, in place of an earlier one of its kind."""
    _known(tag)
    if not dry_run:
        session = records.current()
        session.release_decisions.put(
            ReleaseDecision(
                baseline.repository_of(settings, folder, tag),
                tag,
                kind,
                decided_by=by,
                text=text,
                decided_at=at,
                decided_account=account.signed_in(),
            )
        )
        session.commit()


def status(settings: settings_module.Settings, folder: Path, tag: str) -> list[dict[str, Any]]:
    """Return the state of a release's checks, one row each, with the ATC run's where kept.

    Outcomes: rows for the scans, the media, the bill of materials, the baseline, the problems,
    the promotion decision, the newest reading of the gate step, and the branch the tag's
    commit is on, then the ATC run where the settings name an evidence store.
    """
    decisions = {
        d.kind: (str(d.decided_by or ""), str(d.text or ""), str(d.decided_at or ""))
        for d in records.current().release_decisions.of_release(
            baseline.repository_of(settings, folder, tag), tag
        )
    }
    _known(tag)
    facts = records.current().facts
    scanned = [
        (str(r["category"]), int(r["findings"]), str(r["source"] or "sheet"))
        for r in facts.rows("release_scan", {"tag": tag})
    ]
    files, recorded = len(_media_rows(tag)), recorded_at(folder, tag)
    bills = facts.rows("release_sbom", {"tag": tag})
    billed = (
        (
            bills[0]["source"],
            bills[0]["sha256"],
            len(facts.rows("release_package", {"tag": tag})),
            len(facts.rows("release_advisory", {"tag": tag})),
        )
        if bills
        else None
    )
    marked_repository = history.tag_row(tag, "repository")
    marked = history.tag_row(tag, "commit_id", "repository")
    tagged = None
    if marked is not None:
        owner_of = str(marked[1] or "") or settings.repository or ""
        branch_of_tag = next(
            (c.branch for c in records.current().code.commits(owner_of) if c.id == marked[0]),
            None,
        )
        tagged = (branch_of_tag, marked[1])
    on = str((tagged or [""])[0] or "")
    owner = str((tagged or ["", ""])[1] or settings.repository or "")
    if on and on == settings.branch_of(owner):
        where = "integration branch"
    elif on and on in listing.release_branches(settings, owner):
        where = "release branch"
    else:
        where = "off branch"
    stepped = gates.reading(str((marked_repository or [""])[0] or settings.repository))
    ran = None
    if settings.atc_evidence_store:
        marked = history.require_tag_row(tag, "commit_id", "repository")
        branch = settings.branch_of(str(marked[1] or "")) or settings.integration_branch
        ran = atc.of_commit(str(marked[0]), branch, tag) or (
            "not run",
            "",
            "",
        )
        if not settings.runs_atc(str(marked[1] or "")):
            ran = ("not used", "", "")
    excepted = decisions.get("scan exception")
    state, count = scan_state(
        scanned,
        settings.release_blocking,
        excepted[0] if excepted else "",
        settings.release_blocking_levels,
    )
    detail = ""
    if state == "blocked":
        detail = f"{count} findings in a blocking category"
    elif state == "exception" and excepted:
        detail = f"{count} findings; exception by {excepted[0]}: {excepted[1]}"
    standing = baseline.confirmation(settings, folder, tag)
    declared = baseline.declaration(settings, folder, tag)
    promoted = decisions.get("promotion")
    ran_row = (
        [
            {
                "Check": "ATC",
                "State": ran[0],
                "Detail": f"build {ran[1]}, ATC {ran[2]}" if ran[1] else "",
            }
        ]
        if ran
        else []
    )
    return [
        {"Check": "Scans", "State": state, "Detail": detail},
        {
            "Check": "Media",
            "State": "recorded" if files else "not recorded",
            "Detail": f"{files} files at {recorded}" if files else "",
        },
        {
            "Check": "Bill of materials",
            "State": "recorded" if billed else "not recorded",
            "Detail": (
                f"{billed[0]}, SHA-256 {billed[1]}, {billed[2]} packages, {billed[3]} advisories"
                if billed
                else ""
            ),
        },
        {
            "Check": "Baseline",
            "State": standing.state,
            "Detail": f"by {standing.by} at {standing.at}: {standing.reason}"
            if standing.state != "not confirmed"
            else "",
        },
        {
            "Check": "Problems",
            "State": "declared" if declared else "not declared",
            "Detail": f"{len(declared.problems)} on {declared.day}" if declared else "",
        },
        {
            "Check": "Promotion",
            "State": "decided" if promoted else "not decided",
            "Detail": f"by {promoted[0]} at {promoted[2]}: {promoted[1]}" if promoted else "",
        },
        {
            "Check": "Gate",
            "State": stepped[0] if stepped else "not read",
            "Detail": f"{stepped[1]}, read {stepped[2]}" if stepped else "",
        },
        {"Check": "Branch", "State": on or "not known", "Detail": where},
        *ran_row,
    ]


def blocked(rows: list[dict[str, Any]]) -> bool:
    """Return whether scans, a failed ATC run, or an unconfirmed baseline stop the release."""
    stops = {
        ("Scans", "blocked"),
        ("ATC", "failed"),
        ("Baseline", "not confirmed"),
        ("Baseline", "withdrawn"),
    }
    return any((r["Check"], r["State"]) in stops for r in rows)
