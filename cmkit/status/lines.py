"""The lines of code a release or a period changed, by language, over the product's source."""

import json
import re
from datetime import UTC, datetime
from typing import Any

from cmkit import settings as settings_module
from cmkit import table
from cmkit.api import csvfile, moment
from cmkit.errors import Failure
from cmkit.release import contents, history
from cmkit.settings import TrackedFiles
from cmkit.store import store

COLUMNS = ["Class", "Language", "Files", "Added", "Removed"]
SOURCE, GENERATED, UNTRACKED, OUTSIDE = "source", "generated", "untracked", "outside"


def _pattern(pattern: str, name: str) -> bool:
    """Say whether the pattern names the file: it ends the name, `*` standing for any text."""
    found = ".*".join(re.escape(part) for part in pattern.casefold().split("*"))
    return re.search(found + "$", name) is not None


def classed(path: str, tracked: TrackedFiles) -> tuple[str, str | None]:
    """Return a file's class and, for source, its language.

    Outcomes: outside where no folder holds it; generated where a pattern names it; untracked
    where no language lists an ending of its name; source with its language otherwise, the
    longest listed ending deciding, so `.1.ada` and `.2.ada` can be languages apart from `.ada`.
    Paths, names, and extensions are compared with forward slashes and ignoring capitals.
    """
    found = path.replace("\\", "/").lstrip("/").casefold()
    folders = [f.replace("\\", "/").strip("/").casefold() for f in tracked.folders]
    if not any(found == f or found.startswith(f + "/") for f in folders if f):
        return OUTSIDE, None
    name = found.rsplit("/", 1)[-1]
    if any(_pattern(p, name) for p in tracked.generated):
        return GENERATED, None
    language = language_of(name, tracked)
    return (SOURCE, language) if language else (UNTRACKED, None)


def language_of(name: str, tracked: TrackedFiles) -> str | None:
    """Return the language that lists the longest ending of a file's name, or None.

    The name is compared ignoring capitals, so `.1.ada` and `.2.ada` can be languages apart from
    `.ada`, and a generated file has a language as a source file does.
    """
    name = name.casefold()
    found: str | None = None
    longest = 0
    for language, extensions in tracked.languages.items():
        for extension in extensions:
            if len(extension) > longest and name.endswith(extension.casefold()):
                found, longest = language, len(extension)
    return found


def _merges(db: Any, settings: settings_module.Settings) -> dict[str, str]:
    """Return each merge commit of a pull request completed into the integration branch."""
    return {
        str(merge): str(closed)
        for merge, closed in db.execute(
            "SELECT merge_commit, closed_at FROM pull_request WHERE status = 'completed'"
            " AND target_branch = ? AND merge_commit IS NOT NULL"
            " AND (repository IS NULL OR repository = ? COLLATE NOCASE)",
            (settings.integration_branch, settings.repository),
        )
    }


def delivering_release(
    db: Any, settings: settings_module.Settings, tag: str, since: str | None
) -> list[str]:
    """Return the merge commits of completed pull requests among the commits the release adds."""
    _, added = contents.span(db, tag, since)
    return sorted(c for c in _merges(db, settings) if c in added)


def delivering_period(
    db: Any, settings: settings_module.Settings, first: str, last: str
) -> list[str]:
    """Return the merge commits of pull requests completed into the branch on the days given."""
    return sorted(c for c, closed in _merges(db, settings).items() if first <= closed[:10] <= last)


def counts(
    db: Any, tracked: TrackedFiles, commits: list[str]
) -> tuple[list[dict[str, Any]], list[str]]:
    """Return the rows of counts over the commits, and the commits not counted.

    Outcomes: one source row for each language, most lines added first, then the source total,
    then one row for each other class with files; a file with no counts is a file with no lines;
    each commit whose counts the files load has not read is named.
    """
    languages: dict[str, list[int]] = {}
    others: dict[str, int] = {}
    uncounted: list[str] = []
    for commit in commits:
        scan = db.execute(
            "SELECT counted FROM commit_scan WHERE commit_id = ?", (commit,)
        ).fetchone()
        if not scan or scan[0] != 1:
            uncounted.append(commit)
            continue
        for path, added, removed in db.execute(
            "SELECT path, lines_added, lines_removed FROM commit_file WHERE commit_id = ?",
            (commit,),
        ):
            kind, language = classed(str(path), tracked)
            if kind != SOURCE or language is None:
                others[kind] = others.get(kind, 0) + 1
                continue
            entry = languages.setdefault(language, [0, 0, 0])
            entry[0] += 1
            entry[1] += added or 0
            entry[2] += removed or 0
    rows: list[dict[str, Any]] = [
        {"Class": SOURCE, "Language": name, "Files": f, "Added": a, "Removed": r}
        for name, (f, a, r) in sorted(languages.items(), key=lambda i: (-i[1][1], i[0]))
    ]
    if rows:
        total = [sum(v[i] for v in languages.values()) for i in range(3)]
        rows.append(
            {
                "Class": SOURCE,
                "Language": "Total",
                "Files": total[0],
                "Added": total[1],
                "Removed": total[2],
            }
        )
    rows += [
        {"Class": kind, "Language": "", "Files": n, "Added": "", "Removed": ""}
        for kind, n in sorted(others.items())
    ]
    return rows, uncounted


PERIOD = re.compile(r"^(\d{4}-\d{2}-\d{2}):(\d{4}-\d{2}-\d{2})$")
STATEMENT = "Counts are Git's changed lines, with no weighting by language."


def _commits(
    db: Any, settings: settings_module.Settings, release: str | None, period: str | None
) -> list[str]:
    if release:
        return delivering_release(db, settings, release, None)
    found = PERIOD.match(period or "")
    if not found:
        raise Failure("--period has to be two days, YYYY-MM-DD:YYYY-MM-DD")
    if found.group(1) > found.group(2):
        raise Failure("--period has to start on or before the day it ends")
    return delivering_period(db, settings, found.group(1), found.group(2))


def command(
    settings: settings_module.Settings, release: str | None, period: str | None, as_json: bool
) -> tuple[int, str]:
    """Count a release's or a period's lines, write the CSV file, and return the exit and text."""
    if bool(release) == bool(period):
        raise Failure("Give --release or --period, one of them")
    tracked = settings.tracked_files
    if tracked is None:
        raise Failure("Settings file names no tracked_files section")
    try:
        settings.require_repository()
    except settings_module.SettingMissing as error:
        raise Failure(str(error)) from error
    try:
        with store.connect(settings.folder) as db:
            as_of = moment.of(db, "files")
            rows, uncounted = counts(db, tracked, _commits(db, settings, release, period))
    except (moment.NoLoad, history.NoTag, store.NoStore, store.NotAStore, store.StoreBusy) as error:
        raise Failure(str(error)) from error
    path = csvfile.write(
        settings.output_folder,
        "lines",
        COLUMNS,
        rows,
        as_of,
        csvfile.stamp(datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")),
    )
    code = 1 if uncounted else 0
    if as_json:
        body = {
            "as_of": as_of,
            "load": "files",
            "file": str(path),
            "rows": rows,
            "uncounted": uncounted,
        }
        return code, json.dumps(body, indent=2)
    lines = [
        f"As of {as_of} (files load)",
        table.render(rows),
        STATEMENT,
        *(
            f"Lines not counted for commit {c[:8]}; run cm record load files with code.clone set"
            for c in uncounted
        ),
        f"File: {path}",
    ]
    return code, "\n".join(lines)
