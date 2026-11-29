"""Join an earlier workspace's store into the app's store, each record copied once."""

import json
import shutil
import sqlite3
from contextlib import closing
from dataclasses import dataclass, field
from pathlib import Path

from cmkit import output
from cmkit import settings as settings_module
from cmkit import workspace as workspace_module
from cmkit.errors import Failure
from cmkit.store import store, types


class Refused(Failure):
    """The earlier workspace cannot be joined; the message names why."""


@dataclass
class Joined:
    """What a join copied, found already present, left out, and where its evidence is."""

    copied: dict[str, int] = field(default_factory=dict)
    same: dict[str, int] = field(default_factory=dict)
    left_out: list[tuple[str, str]] = field(default_factory=list)
    unowned: int = 0
    evidence: Path | None = None
    left_behind: Path | None = None


def assigned(record_type: types.RecordType) -> bool:
    """Return whether the store assigns the record type's number, so a join numbers it anew."""
    return record_type.key == ("id",) and any(
        f.name == "id" and "assigned by the store" in f.description for f in record_type.fields
    )


def _earlier_settings(earlier: Path) -> settings_module.Settings:
    try:
        return settings_module.load(earlier)
    except (
        settings_module.NoSettingsFile,
        settings_module.BadSettingsFile,
        settings_module.SettingMissing,
    ) as error:
        raise Refused(f"{earlier} has no settings file the kit can read: {error}") from error


def _sheet_lines(
    db: sqlite3.Connection, record_type: types.RecordType, result: Joined, default: str
) -> None:
    """Copy a sheet's lines after the app's, a line for each repository given the default.

    A line the app's sheet has with the same values, its repository given, is kept once.
    """
    name = record_type.name
    rest = [f.name for f in record_type.fields if f.name != "position"]
    last = db.execute(f'SELECT COALESCE(MAX(position), 0) FROM main."{name}"').fetchone()[0]
    rows = db.execute(f'SELECT {", ".join(rest)} FROM earlier."{name}" ORDER BY position')
    match = " AND ".join(f"{c} IS ?" for c in rest)
    lines = []
    for row in rows.fetchall():
        line = tuple(
            default if c == "repository" and v in (None, "") else v
            for c, v in zip(rest, row, strict=True)
        )
        if db.execute(f'SELECT 1 FROM main."{name}" WHERE {match}', line).fetchone():
            result.same[name] = result.same.get(name, 0) + 1
        else:
            lines.append(line)
    fresh = [(last + n, *line) for n, line in enumerate(lines, start=1)]
    db.executemany(
        f'INSERT INTO main."{name}" (position, {", ".join(rest)})'
        f" VALUES (?, {', '.join('?' for _ in rest)})",
        fresh,
    )
    if fresh:
        result.copied[name] = len(fresh)


def _copy(
    db: sqlite3.Connection, record_type: types.RecordType, result: Joined, default: str = ""
) -> None:
    """Copy one record type's rows from the attached earlier store into the app's store."""
    name = record_type.name
    columns = [f.name for f in record_type.fields]
    listed = ", ".join(columns)
    if record_type.key == ("position",):
        _sheet_lines(db, record_type, result, default)
        return
    if assigned(record_type):
        rest = [c for c in columns if c != "id"]
        kept = ", ".join(rest)
        rows = db.execute(f'SELECT {kept} FROM earlier."{name}"').fetchall()
        fresh = 0
        for row in rows:
            match = " AND ".join(f"{c} IS ?" for c in rest)
            if db.execute(f'SELECT 1 FROM main."{name}" WHERE {match}', row).fetchone():
                result.same[name] = result.same.get(name, 0) + 1
                continue
            db.execute(
                f'INSERT INTO main."{name}" ({kept}) VALUES ({", ".join("?" for _ in rest)})', row
            )
            fresh += 1
        if fresh:
            result.copied[name] = fresh
        return
    key = list(record_type.key)
    on_key = " AND ".join(f"m.{k} IS e.{k}" for k in key)
    same_values = " AND ".join(f"m.{c} IS e.{c}" for c in columns)
    same = db.execute(
        f'SELECT COUNT(*) FROM earlier."{name}" e JOIN main."{name}" m ON {on_key}'
        f" WHERE {same_values}"
    ).fetchone()[0]
    differing = db.execute(
        f'SELECT {", ".join("e." + k for k in key)} FROM earlier."{name}" e'
        f' JOIN main."{name}" m ON {on_key} WHERE NOT ({same_values})'
    ).fetchall()
    copied = db.execute(
        f'INSERT INTO main."{name}" ({listed}) SELECT {", ".join("e." + c for c in columns)}'
        f' FROM earlier."{name}" e WHERE NOT EXISTS'
        f' (SELECT 1 FROM main."{name}" m WHERE {on_key})'
    ).rowcount
    if same:
        result.same[name] = same
    if copied:
        result.copied[name] = copied
    result.left_out += [(name, ", ".join(str(v) for v in row)) for row in differing]


def join(
    folder: Path, earlier: Path, at: str, dry_run: bool, output_folder: Path | None = None
) -> Joined:
    """Copy each record of the earlier workspace's store into the app's store in the folder.

    Outcomes: a record of a branch's decisions takes the repository whose integration branch it
    names in the earlier settings; a record whose number the store assigns takes the next
    number; a sheet's line follows the app's lines, and one that fits each repository fits
    the earlier settings' default repository; a record present with the same values is kept
    once; a record whose key is present with other values is left out and named; the
    earlier store is not changed; the store copy the join works on is removed, or named
    where it cannot be; the counts and the records left out are written as evidence,
    unless a dry run, which writes nothing;
    Refused for a folder with no store or no settings file.
    """
    source = workspace_module.store(earlier)
    if not source.is_file():
        raise Refused(f"No record store in {earlier}; give the project workspace's folder")
    found = _earlier_settings(earlier)
    owners = store.branch_owners(found.repositories())
    out = output_folder or workspace_module.output(folder)
    work = output.folder(out) / f"join-{at.replace(':', '').replace('-', '')}"
    work.mkdir(parents=True, exist_ok=True)
    result = Joined()
    try:
        copy = workspace_module.store(work)
        shutil.copyfile(source, copy)
        store.bring_copy_forward(work)
        store.create(work, owners)
        with closing(sqlite3.connect(copy)) as held:
            for name in store.DECISIONS:
                result.unowned += held.execute(
                    f'SELECT COUNT(*) FROM "{name}" WHERE repository IS NULL'
                ).fetchone()[0]
        with closing(store.connect(folder)) as db:
            store.require_later_keys(db)
            db.execute("ATTACH DATABASE ? AS earlier", (str(copy),))
            db.execute("BEGIN IMMEDIATE")
            for record_type in types.RECORD_TYPES:
                _copy(db, record_type, result, found.repository or "")
            if dry_run:
                db.rollback()
            else:
                db.commit()
            db.execute("DETACH DATABASE earlier")
    finally:
        try:
            shutil.rmtree(work)
        except OSError:
            result.left_behind = work
    if dry_run:
        return result
    result.evidence = output.evidence_path(out, "record-join", at)
    result.evidence.write_text(
        json.dumps(
            {
                "earlier": str(earlier),
                "joined_at": at,
                "copied": result.copied,
                "same": result.same,
                "left_out": [{"record_type": t, "key": k} for t, k in result.left_out],
                "decisions_with_no_repository": result.unowned,
            },
            indent=2,
        ),
        encoding="utf-8",
        newline="\n",
    )
    return result


def text(result: Joined, dry_run: bool, folder: Path) -> str:
    """Return the join's counts for a person, one record type to a line."""
    names = sorted(set(result.copied) | set(result.same))
    lines = [
        f"{n}: {result.copied.get(n, 0)} copied, {result.same.get(n, 0)} already present"
        for n in names
    ]
    lines += [f"Left out: {t} {k}" for t, k in result.left_out]
    if result.unowned:
        lines.append(
            f"Decisions with no repository: {result.unowned}; the project workspace's settings name"
            " no one repository for their branch"
        )
    if result.left_behind is not None:
        lines.append(
            f"Remove {result.left_behind}; the join could not, and it has a copy of the project"
            " workspace's store"
        )
    if result.evidence is not None:
        lines.append(f"Evidence: {output.shown(result.evidence, folder)}")
    if dry_run:
        lines.append("Dry run: nothing written")
    return "\n".join(lines) or "Nothing to join"
