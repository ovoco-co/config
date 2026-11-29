"""Run the record verbs: each takes the parsed arguments and returns the exit code and text."""

import argparse
import json
import os
import sys
from pathlib import Path

from cmkit import api, extensions, settings, table
from cmkit import workspace as workspace_module
from cmkit.errors import Failure
from cmkit.record import export as record_export
from cmkit.record import fields as record_fields
from cmkit.record import find as record_find
from cmkit.record import join as record_join
from cmkit.record import load_code, load_files, load_objectives, load_people, load_work_items, walk
from cmkit.record import manual as record_manual
from cmkit.record import model as record_model
from cmkit.record import restart as record_restart
from cmkit.record import start as record_start
from cmkit.store import store
from cmkit.store import types as record_types


def _kit_manual_lines(clone: Path | None) -> dict[str, str]:
    """Return the manual lines start knows: the kit's environment, its folder, and the clone."""
    found: dict[str, str] = {}
    if sys.prefix != sys.base_prefix:
        found["kit-env"] = sys.prefix
    kit = Path(__file__).resolve().parents[2]
    if any((kit / folder / "Manual.md").is_file() for folder in ("docs", "core/docs")):
        found["kit-repository"] = str(kit)
        found["docs-folder"] = str(kit / "docs")
    if clone is not None:
        found["clone-folder"] = str(clone.resolve())
    return found


def _after(step: walk.Step) -> dict[str, str]:
    return {"step": step.title, "page": step.place, "section": step.heading, "file": step.file}


def _forward(folder: Path, s: settings.Settings) -> None:
    """Add the tables and columns the store lacks; a store waiting for the upgrade still reads."""
    store.create(folder, api.branch_owners(s))


RECORDS = "records"


def start(args: argparse.Namespace) -> tuple[int, str]:
    """Write the settings file from its values and create the store."""
    folder = settings.workspace_folder(args.workspace)
    paths = [Path(one) for one in args.clone]
    clone = paths[0] if paths else None
    named_form = len(args.repository) > 1 or any("=" in r for r in args.repository)
    if named_form and args.integration_branch:
        raise record_start.Refused(
            "--integration-branch goes with one --repository <name>; give"
            " <name>=<integration-branch> for each repository in its place"
        )
    named = record_start.named(args.repository) if named_form else []
    found = [record_start.from_clone(path) for path in paths]
    cloned = {settings.folded(f["repository"][0]) for f in found}
    branches = {n: b for n, b, _ in named if settings.folded(n) in cloned}
    named = [r for r in named if settings.folded(r[0]) not in cloned]
    given = {line: getattr(args, line) for line in record_start.OPTIONS if line != "repository"}
    given["repository"] = None if named_form else (args.repository or [None])[0]
    if named and not paths:
        given["repository"], given["integration_branch"] = named[0][0], named[0][1]
    from_clone = dict(found[0]) if found else {}
    named_first = settings.folded(found[0]["repository"][0]) if found else ""
    first_branch = next((b for n, b in branches.items() if settings.folded(n) == named_first), None)
    if first_branch:
        from_clone["integration_branch"] = (first_branch, record_start.GIVEN)
    repositories = record_start.clones(found, paths, branches) if len(paths) > 1 else []
    new = not workspace_module.settings_file(folder).exists()
    chosen, sources = record_start.chosen_values(
        given, from_clone, record_start.defaults(folder) if new else {}
    )
    if clone is not None and "integration_branch" not in chosen:
        raise record_start.Refused(record_start.no_default(clone, found[0]["repository"][0]))
    record_start.values({line: chosen.get(line) for line in record_start.OPTIONS})
    manual = _kit_manual_lines(clone) if new else {}
    if repositories:
        first = (chosen["repository"], chosen["integration_branch"], repositories[0][2])
        repositories = [first, *repositories[1:]]
    elif clone is not None:
        repositories = [(chosen["repository"], chosen["integration_branch"], str(clone.resolve()))]
    repositories = [*repositories, *(named if paths else named[1:])]
    if named and not paths:
        repositories = [named[0], *repositories]
    record_start.once(repositories)
    planned = record_start.plan(folder, chosen, args.dry_run, sources, manual, repositories)
    if planned.differences:
        raise Failure(record_start.refusal(planned))
    created = None if args.dry_run or planned.already else record_start.make(folder, planned)
    return 0, record_start.text(planned, created, args.json)


def _walk_settings(folder: Path) -> settings.Settings:
    """Return the folder's settings, read through the server where it has the app's file."""
    if settings.app_server(folder) is None:
        return settings.load(folder)
    return api.joined_settings(folder, None)


def resume(args: argparse.Namespace) -> tuple[int, str]:
    """List the steps done and name the next, or run the next step's command."""
    folder = settings.workspace_folder(args.workspace)
    try:
        walked = walk.walk(folder, os.environ, _walk_settings)
    except walk.Unreadable as error:
        raise Failure(str(error)) from error
    shown = walk.as_json(walked) if args.json else walk.text(walked)
    command = walk.argv(walked, args.workspace)
    if not args.run or not command:
        return walked.exit, shown
    print(f"Running: cm {' '.join(command)}", flush=True)
    return args.cm(command), ""


def restart(args: argparse.Namespace) -> tuple[int, str]:
    """Empty the store's rows and the output folder, after the question or --yes."""
    s = api.settings_of(args)
    listed = record_restart.listing(s)
    if listed.empty:
        return 0, f"Nothing to empty in {s.folder}"
    if args.dry_run:
        if args.json:
            return 0, record_restart.as_json(listed, False, None)
        return 0, f"{record_restart.text(listed)}\nDry run: nothing emptied"
    if not args.yes:
        if not sys.stdin.isatty():
            raise Failure("No terminal to ask; give --yes to empty without the question")
        print(record_restart.text(listed))
        if input(record_restart.QUESTION).strip() != "yes":
            return 1, "Nothing emptied"
    left = record_restart.empty(s)
    upcoming = walk.walk(s.folder, os.environ, _walk_settings).next
    after = _after(upcoming[0]) if upcoming else None
    code = 1 if left else 0
    if args.json:
        return code, record_restart.as_json(listed, True, after)
    lines = [f"Emptied {len(listed.rows)} record types and {s.output_folder}"]
    lines += [f"Could not remove {entry}; close the program that has it open" for entry in left]
    if after:
        lines += [f"Next: {after['step']}", f"Page: {after['page']}"]
    return code, "\n".join(lines)


def create(args: argparse.Namespace) -> tuple[int, str]:
    """Create the record store, or bring an existing one forward."""
    s = api.settings_of(args)
    folder = s.folder
    result = store.create(folder, api.branch_owners(s))
    if isinstance(result, store.Created):
        return 0, f"Created {store.STORE_FILE} with {result.types} record types"
    added = [
        f"{n} {word if n == 1 else word + 's'}"
        for n, word in ((result.added, "record type"), (result.columns, "column"))
        if n
    ]
    if added:
        lines = [f"{store.STORE_FILE} exists; added {' and '.join(added)}"]
    elif result.backup is not None:
        lines = [f"{store.STORE_FILE} exists; brought forward"]
    else:
        lines = [f"{store.STORE_FILE} exists; nothing changed"]
    if result.backup is not None:
        lines.append(f"Backed up to {result.backup}")
    if result.waiting:
        lines.append(
            "A migration waits to change the store's keys. Run cm workspace upgrade --dry-run,"
            " then cm workspace upgrade"
        )
    return 0, "\n".join(lines)


def status(args: argparse.Namespace) -> tuple[int, str]:
    """Count the rows of each record type."""
    s = api.settings_of(args)
    folder = s.folder
    if workspace_module.store(folder).is_file():
        _forward(folder, s)
    counts = store.status(folder)
    if args.json:
        return 0, json.dumps(counts, indent=2)
    rows = [{"Record type": name, "Rows": count} for name, count in counts.items()]
    return 0, table.render(rows)


def join(args: argparse.Namespace) -> tuple[int, str]:
    """Copy a project workspace's records into the store."""
    s = api.settings_of(args)
    store.create(s.folder, api.branch_owners(s))
    at = api.now()
    result = record_join.join(
        s.folder, Path(args.project_workspace), at, args.dry_run, output_folder=s.output_folder
    )
    return 0, record_join.text(result, args.dry_run, s.folder)


def types(args: argparse.Namespace) -> tuple[int, str]:
    """List the record types and their fields, or print the records reference page."""
    if args.markdown:
        return 0, record_types.markdown()
    if args.json:
        return 0, record_types.as_json()
    rows = [
        {"Record type": t.name, "Field": f.name, "Type": f.type, "Description": f.description}
        for t in record_types.RECORD_TYPES
        for f in t.fields
    ]
    return 0, table.render(rows)


def find(args: argparse.Namespace) -> tuple[int, str]:
    """Name the records a file or a SHA-256 checksum is."""
    s = api.settings_of(args)
    checksum = record_find.checksum_of(args.value)
    if checksum is None:
        raise Failure(f"{args.value} is neither a file nor a SHA-256 checksum")
    found = record_find.matches(s, s.folder, checksum)
    code = 0 if found else 1
    if args.json:
        listed = [{"kind": m.kind, "record": m.record} for m in found]
        return code, json.dumps({"checksum": checksum, "matches": listed}, indent=2)
    if not found:
        return code, f"{checksum} matches no record"
    return code, "\n".join(record_find.text(m) for m in found)


def fields(args: argparse.Namespace) -> tuple[int, str]:
    """List a work item type's fields on the server."""
    return record_fields.command(api.settings_of(args), args.type, args.json)


def model(args: argparse.Namespace) -> tuple[int, str]:
    """Write the model files for a modeling tool."""
    return 0, "\n".join(str(path) for path in record_model.export(api.settings_of(args)))


def manual(args: argparse.Namespace) -> tuple[int, str]:
    """Write the manual with the workspace's values."""
    folder = settings.workspace_folder(args.workspace)
    started = workspace_module.settings_file(folder).is_file()
    found = (
        api.settings_of(args) if started else settings.unstarted(folder, _kit_manual_lines(None))
    )
    report = record_manual.build(found, Path(args.docs), [Path(p) for p in args.others])
    if not started:
        report.unstarted, report.unused = folder, []
    if args.json:
        body = {
            "folder": str(report.folder),
            "settings_file": started,
            "pages": report.pages,
            "filled": report.filled,
            "unused": report.unused,
            "fillable": report.fillable,
            "powershell_left": report.powershell_left,
            "left": report.left,
        }
        return (1 if report.flagged() else 0), json.dumps(body, indent=2)
    return (1 if report.flagged() else 0), record_manual.text(report)


def export(args: argparse.Namespace) -> tuple[int, str]:
    """Write the records as CSV files for the warehouse, in the output folder."""
    s = api.settings_of(args)
    out = s.output_folder / RECORDS
    if workspace_module.store(s.folder).is_file():
        _forward(s.folder, s)
    written = record_export.write(s.folder, out, args.type, s.name, s.network)
    manifest = out / record_export.MANIFEST
    if args.json:
        return 0, manifest.read_text(encoding="utf-8").rstrip()
    rows = [{"Record type": w.type, "File": w.file, "Rows": w.rows} for w in written]
    return 0, f"{table.render(rows)}\nWrote {manifest}"


def load(args: argparse.Namespace) -> tuple[int, str]:
    """Run one loader: work items, code, tags, files, objectives, or people."""
    if args.reload and args.loader != "work-items":
        raise Failure("--reload is for the work-items loader")
    if args.sheet and args.loader != "objectives":
        raise Failure("A sheet is for the objectives loader")
    if args.repository and args.loader != "files":
        raise Failure("--repository is for the files load; the other loads read each repository")
    if args.loader == "objectives":
        return load_objectives.command(api.settings_of(args), args.sheet, args.dry_run, args.json)
    if args.loader == "code":
        return load_code.command(api.settings_of(args), args.dry_run, args.json)
    if args.loader == "files":
        return load_files.command(api.settings_on(args), args.dry_run, args.json)
    if args.loader in extensions.LOADERS:
        given = extensions.function(extensions.LOADERS[args.loader])
        loaded: tuple[int, str] = given(api.settings_of(args), args.dry_run, args.json)
        return loaded
    if args.loader == "people":
        return load_people.command(api.settings_of(args), args.dry_run, args.json)
    return api.per_project(
        args, lambda found: load_work_items.command(found, args.dry_run, args.json, args.reload)
    )
