"""A release's baseline confirmation, and the problems it declares it ships with (Releases)."""

from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path
from typing import Any

from cmkit import settings as settings_module
from cmkit.governance import findings
from cmkit.record import store
from cmkit.release import history
from cmkit.status.metrics import under

CONFIRMED = "baseline confirmed"
CLOSED = frozenset({"Completed", "Removed"})
DR = "DR"


class Refused(Exception):
    """The command cannot go on; the message says why."""


@dataclass(frozen=True)
class Confirmation:
    """A release's baseline confirmation and whether it stands."""

    state: str
    by: str = ""
    reason: str = ""
    at: str = ""
    commit: str = ""


def _tag_commit(db: Any, tag: str) -> str:
    found = db.execute("SELECT commit_id FROM tag WHERE name = ?", (tag,)).fetchone()
    if not found:
        raise history.NoTag(f"Tag {tag} is not in the store; run cm record load tags")
    return str(found[0] or "")


def confirmation(folder: Path, tag: str) -> Confirmation:
    """Return the release's confirmation: confirmed, not confirmed, or withdrawn by the tag's move.

    Outcomes: withdrawn where the tag now names another commit than the one confirmed; a store
    made before the confirmation gains its column first.
    """
    store.create(folder)
    with store.connect(folder) as db:
        now = _tag_commit(db, tag)
        found = db.execute(
            "SELECT decided_by, text, decided_at, commit_id FROM release_decision"
            " WHERE tag = ? AND kind = ?",
            (tag, CONFIRMED),
        ).fetchone()
    if not found:
        return Confirmation("not confirmed")
    by, reason, at, commit = (str(v or "") for v in found)
    state = "confirmed" if commit == now else "withdrawn"
    return Confirmation(state, by, reason, at, commit)


def confirm(
    settings: settings_module.Settings,
    folder: Path,
    tag: str,
    by: str,
    reason: str,
    at: str,
    dry_run: bool,
) -> str:
    """Record the baseline's confirmation with the commit the tag names, and return the commit.

    Outcomes: Refused, recording nothing, while the release's findings say it may not ship.
    """
    store.create(folder)
    report = findings.rows(settings, folder, tag, None)
    if not report.may_ship:
        stopping = [r for r in report.rows if r["Disposition"] in findings.STOPPING]
        named = ", ".join(str(r["Commit"]) for r in stopping)
        raise Refused(
            f"{tag} may not ship: {len(stopping)} findings open or overdue ({named});"
            " settle them as cm governance findings shows, then confirm"
        )
    with store.connect(folder) as db:
        commit = _tag_commit(db, tag)
        if not dry_run:
            db.execute(
                "INSERT OR REPLACE INTO release_decision"
                " (tag, kind, decided_by, text, decided_at, commit_id) VALUES (?,?,?,?,?,?)",
                (tag, CONFIRMED, by, reason, at, commit),
            )
            db.commit()
    return commit


def require_confirmed(folder: Path, tag: str) -> None:
    """Refuse a release whose baseline is not confirmed, or was withdrawn by the tag's move."""
    found = confirmation(folder, tag)
    if found.state != "confirmed":
        raise Refused(
            f"The baseline of {tag} is {found.state}; confirm it with cm release confirm first"
        )


@dataclass(frozen=True)
class ProblemRevision:
    """One revision of a work item, as the declaration reads it."""

    number: int
    revision: int
    kind: str
    title: str
    state: str
    category: str
    changed: str
    change_type: str | None
    duplicate_of: int | None
    area: str = ""


@dataclass(frozen=True)
class Problem:
    """A problem open on the release's day, with its state then."""

    number: int
    kind: str
    title: str
    state: str
    category: str


def _day(moment: str) -> date:
    return datetime.fromisoformat(moment.replace("Z", "+00:00")).date()


def open_problems(
    revisions: list[ProblemRevision],
    day: date,
    defect_types: list[str],
    dr_types: set[str],
    area: str | None = None,
) -> tuple[list[Problem], list[int]]:
    """Return the problems open at the end of the day, and the Duplicates left out.

    Outcomes: a defect or a DR Feature, at its last revision on or before the day, whose state's
    category does not close it; a work item with no revision by then is left out; with an area,
    one whose area path then is neither the area nor a path under it is left out.
    """
    defects = {t.casefold() for t in defect_types}
    latest: dict[int, ProblemRevision] = {}
    for one in sorted(revisions, key=lambda r: (r.number, r.revision)):
        if one.changed and _day(one.changed) <= day:
            latest[one.number] = one
    found: list[Problem] = []
    duplicates: list[int] = []
    for number, one in sorted(latest.items()):
        is_dr = one.change_type in dr_types
        if one.kind.casefold() not in defects and not is_dr:
            continue
        if one.category in CLOSED:
            continue
        if area and not under(one.area, area):
            continue
        if one.duplicate_of is not None:
            duplicates.append(number)
            continue
        found.append(Problem(number, one.kind, one.title, one.state, DR if is_dr else ""))
    return found, duplicates


@dataclass
class Declaration:
    """The problems a release declared, on its day, with each one's state now."""

    tag: str
    day: str
    source: str
    recorded_at: str
    problems: list[Problem] = field(default_factory=list)
    duplicates: list[int] = field(default_factory=list)
    now: dict[int, str] = field(default_factory=dict)
    recorded: bool = False


def _revisions(db: Any) -> list[ProblemRevision]:
    return [
        ProblemRevision(
            int(n),
            int(r),
            k or "",
            t or "",
            s or "",
            c or "",
            ch or "",
            ct,
            None if d is None else int(d),
            a or "",
        )
        for n, r, k, t, s, c, ch, ct, d, a in db.execute(
            "SELECT id, rev, type, title, state, state_category, changed, change_type,"
            " duplicate_of, area_path FROM work_item"
        )
    ]


def _states_now(db: Any) -> dict[int, str]:
    return {
        int(n): str(s or "")
        for n, s in db.execute(
            "SELECT w.id, w.state FROM work_item w JOIN (SELECT id, MAX(rev) AS rev FROM work_item"
            " GROUP BY id) l ON l.id = w.id AND l.rev = w.rev"
        )
    }


def declaration(folder: Path, tag: str) -> Declaration | None:
    """Return the release's declaration with each problem's state now, or None.

    Outcomes: a store made before the declaration gains its tables first.
    """
    store.create(folder)
    with store.connect(folder) as db:
        _tag_commit(db, tag)
        head = db.execute(
            "SELECT declared_on, source, recorded_at FROM problem_declaration WHERE tag = ?",
            (tag,),
        ).fetchone()
        if not head:
            return None
        rows = db.execute(
            "SELECT work_item_id, type, title, state, category FROM declared_problem"
            " WHERE tag = ? ORDER BY work_item_id",
            (tag,),
        ).fetchall()
        now = _states_now(db)
    found = Declaration(tag, str(head[0]), str(head[1]), str(head[2]))
    found.problems = [Problem(int(n), k, t, s, c or "") for n, k, t, s, c in rows]
    found.now = {p.number: now.get(p.number, "") for p in found.problems}
    return found


def declare(
    settings: settings_module.Settings,
    folder: Path,
    tag: str,
    at: str,
    dry_run: bool,
    area: str | None = None,
) -> Declaration:
    """Record, once, the problems open on the release's day; return the declaration.

    Outcomes: the earlier declaration, recording nothing, where the release has one; the day is
    the standing confirmation's, or else the tag's; with an area, the problems of that area
    path and the paths under it alone.
    """
    earlier = declaration(folder, tag)
    if earlier is not None:
        return earlier
    standing = confirmation(folder, tag)
    with store.connect(folder) as db:
        tagged = db.execute("SELECT tagged_at FROM tag WHERE name = ?", (tag,)).fetchone()[0]
        if standing.state == "confirmed":
            day, source = _day(standing.at), CONFIRMED
        else:
            day, source = _day(str(tagged)), "tagged"
        dr_types = {k for k, v in settings.categories.items() if v == DR}
        problems, duplicates = open_problems(
            _revisions(db), day, settings.defect_types, dr_types, area
        )
        made = Declaration(tag, day.isoformat(), source, at, problems, duplicates, recorded=True)
        made.now = {p.number: p.state for p in problems}
        if not dry_run:
            db.execute(
                "INSERT INTO problem_declaration (tag, declared_on, source, recorded_at, problems)"
                " VALUES (?,?,?,?,?)",
                (tag, made.day, source, at, len(problems)),
            )
            db.executemany(
                "INSERT INTO declared_problem (tag, work_item_id, type, title, state, category)"
                " VALUES (?,?,?,?,?,?)",
                [(tag, p.number, p.kind, p.title, p.state, p.category) for p in problems],
            )
            db.commit()
    return made
