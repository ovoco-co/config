"""Run the record verbs: each takes the parsed arguments and returns the exit code and text."""

import argparse
import json
from pathlib import Path

from cmkit import api, extensions, layout, settings, table
from cmkit.database import types as record_types
from cmkit.errors import Failure
from cmkit.record import accounts as record_accounts
from cmkit.record import fields as record_fields
from cmkit.record import find as record_find
from cmkit.record import load_code, load_files, load_objectives, load_people, load_work_items
from cmkit.record import model as record_model
from cmkit.record import start as record_start


def start(args: argparse.Namespace) -> tuple[int, str]:
    """Write the settings file from its values."""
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
    new = not layout.settings_file(folder).exists()
    if not args.repository and not paths:
        raise record_start.Refused(record_start.unnamed(folder, new))
    chosen, sources = record_start.chosen_values(
        given, from_clone, record_start.defaults(folder) if new else {}
    )
    if clone is not None and "integration_branch" not in chosen:
        raise record_start.Refused(record_start.no_default(clone, found[0]["repository"][0]))
    record_start.values({line: chosen.get(line) for line in record_start.OPTIONS})
    if repositories:
        first = (chosen["repository"], chosen["integration_branch"], repositories[0][2])
        repositories = [first, *repositories[1:]]
    elif clone is not None:
        repositories = [(chosen["repository"], chosen["integration_branch"], str(clone.resolve()))]
    repositories = [*repositories, *(named if paths else named[1:])]
    if named and not paths:
        repositories = [named[0], *repositories]
    record_start.once(repositories)
    projects = record_start.clone_projects(found)
    planned = record_start.plan(folder, chosen, args.dry_run, sources, repositories, projects)
    if planned.differences:
        raise Failure(record_start.refusal(planned))
    if not (args.dry_run or planned.already):
        record_start.make(folder, planned)
    return 0, record_start.text(planned, args.json)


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
    found = record_find.matches(s, checksum)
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


def accounts(args: argparse.Namespace) -> tuple[int, str]:
    """Write the accounts and group memberships for cm cmdb exchange people."""
    api.settings_of(args)
    made = record_accounts.write(Path(args.out))
    return 0, "\n".join(f"Wrote {path}" for path in made)
