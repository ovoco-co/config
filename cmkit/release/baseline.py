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


class NoArea(Exception):
    """The project has no area of the path given."""


class NoDeclaration(Exception):
    """The release has no declaration to make again."""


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
        store.require_later_keys(db)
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


@dataclass(frozen=True)
class Again:
    """Who declares a release's problems again, and why."""

    by: str
    reason: str


@dataclass(frozen=True)
class Withdrawn:
    """An earlier declaration of a release, which one made again took the place of."""

    number: int
    day: str
    problems: int
    by: str
    at: str
    reason: str


def area_paths(tree: dict[str, Any]) -> list[str]:
    """Return each area path of a project's area tree, the project's name then each level."""

    def walk(node: dict[str, Any], above: str) -> list[str]:
        path = f"{above}\\{node['name']}" if above else str(node["name"])
        return [path, *(p for child in node.get("children") or [] for p in walk(child, path))]

    return walk(tree, "")


def known_area(paths: list[str], area: str) -> bool:
    """Say whether the area path is one of the paths, ignoring capitals and a last backslash."""
    wanted = area.rstrip("\\").casefold()
    return any(path.casefold() == wanted for path in paths)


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
    number: int = 1
    area: str = ""
    withdrawn: list[Withdrawn] = field(default_factory=list)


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
    """Return the release's standing declaration with each problem's state now, or None.

    Outcomes: the declaration not withdrawn, with each earlier one that a declaration made
    again took the place of; a store made before the declaration gains its tables first, and
    one made before a declaration could be made again gains its key, its declaration the first.
    """
    store.create(folder)
    with store.connect(folder) as db:
        _tag_commit(db, tag)
        head = db.execute(
            "SELECT declared_on, source, recorded_at, number, area FROM problem_declaration"
            " WHERE tag = ? AND withdrawn_at IS NULL",
            (tag,),
        ).fetchone()
        if not head:
            return None
        rows = db.execute(
            "SELECT work_item_id, type, title, state, category FROM declared_problem"
            " WHERE tag = ? AND declaration = ? ORDER BY work_item_id",
            (tag, head[3]),
        ).fetchall()
        earlier = db.execute(
            "SELECT number, declared_on, problems, withdrawn_by, withdrawn_at, withdrawn_reason"
            " FROM problem_declaration WHERE tag = ? AND withdrawn_at IS NOT NULL ORDER BY number",
            (tag,),
        ).fetchall()
        now = _states_now(db)
    found = Declaration(tag, str(head[0]), str(head[1]), str(head[2]))
    found.number, found.area = int(head[3] or 1), str(head[4] or "")
    found.problems = [Problem(int(n), k, t, s, c or "") for n, k, t, s, c in rows]
    found.now = {p.number: now.get(p.number, "") for p in found.problems}
    found.withdrawn = [
        Withdrawn(int(n), str(day), int(count or 0), str(by or ""), str(at), str(why or ""))
        for n, day, count, by, at, why in earlier
    ]
    return found


def area_of(settings: settings_module.Settings, folder: Path, tag: str) -> str | None:
    """Return the area path the settings file gives the tag's repository, or None.

    Outcomes: the area of the repository the store has the tag in, or of the code section's
    for a tag stored with no repository; None where its table has no area line; NoTag for a
    tag the store lacks.
    """
    store.create(folder)
    with store.connect(folder) as db:
        found = db.execute("SELECT repository FROM tag WHERE name = ?", (tag,)).fetchone()
    if not found:
        raise history.NoTag(f"Tag {tag} is not in the store; run cm record load tags")
    return settings.area_of(str(found[0] or settings.repository or "")) or None


def declare(
    settings: settings_module.Settings,
    folder: Path,
    tag: str,
    at: str,
    dry_run: bool,
    area: str | None = None,
    again: Again | None = None,
) -> Declaration:
    """Record the problems open on the release's day; return the declaration.

    Outcomes: the earlier declaration, recording nothing, where the release has one; the day is
    the standing confirmation's, or else the tag's; with an area, the problems of that area
    path and the paths under it alone; with again, a declaration with the next number, and the
    earlier one kept and marked withdrawn; NoDeclaration with again where the release has none.
    """
    earlier = declaration(folder, tag)
    if earlier is not None and again is None:
        return earlier
    if earlier is None and again is not None:
        raise NoDeclaration(f"{tag} has no declaration to make again; leave --again out")
    standing = confirmation(folder, tag)
    with store.connect(folder) as db:
        store.require_later_keys(db)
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
        made.area = area or ""
        if earlier is not None and again is not None:
            made.number = earlier.number + 1
            made.withdrawn = [
                *earlier.withdrawn,
                Withdrawn(
                    earlier.number,
                    earlier.day,
                    len(earlier.problems),
                    again.by,
                    at,
                    again.reason,
                ),
            ]
        if not dry_run:
            if again is not None:
                db.execute(
                    "UPDATE problem_declaration SET withdrawn_by = ?, withdrawn_at = ?,"
                    " withdrawn_reason = ? WHERE tag = ? AND withdrawn_at IS NULL",
                    (again.by, at, again.reason, tag),
                )
            db.execute(
                "INSERT INTO problem_declaration"
                " (tag, declared_on, source, recorded_at, problems, number, area)"
                " VALUES (?,?,?,?,?,?,?)",
                (tag, made.day, source, at, len(problems), made.number, area or None),
            )
            db.executemany(
                "INSERT INTO declared_problem"
                " (tag, work_item_id, type, title, state, category, declaration)"
                " VALUES (?,?,?,?,?,?,?)",
                [
                    (tag, p.number, p.kind, p.title, p.state, p.category, made.number)
                    for p in problems
                ],
            )
            db.commit()
    return made
