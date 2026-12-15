"""The cmdb module of cm: its nouns and verbs, its options, and its section of the settings.

It imports only the standard library, so cm lists the module without loading the CMDB's code.
"""

import argparse
from typing import Any

from cmdbkit import __version__

NAME = "cmdb"
HELP = "the CM database and its records"
CM_KIT = "==0.25.20"
HANDLER = "cmdbkit.cli:dispatch_module"
# The module's section of cm-kit's settings file: each line with the kind of value it takes.
SECTION = "cmdb"
SECTION_LINES: dict[str, type] = {
    "server": str,
    "port": int,
    "database": str,
    "authentication": str,
    "user": str,
    "password_variable": str,
    "rebuildable": bool,
    "backup_folder": str,
    "rebuild_user": str,
    "rebuild_password_variable": str,
    "certificate": str,
    "model": str,
    "data": str,
    "library": str,
}
REQUIRED = ("server", "database")
SIGN_INS = ("sql", "windows")
KIND_WORDS: dict[type, str] = {str: "text", int: "a whole number", bool: "true or false"}
# The commands that only read the workspace, so two of them run at once; each other writes.
READS = frozenset(
    {
        ("records", "check"),
        ("records", "measures"),
        ("records", "approvals"),
        ("model", "check"),
        ("model", "mapping"),
    }
)


def check_section(lines: dict[str, Any]) -> list[str]:
    """Return the faults of the cmdb section: a line of the wrong kind, a blank, or one missing.

    Outcomes: each line whose value is not of its kind or is blank text is named, then each
    required line the section lacks, then a sign-in other than sql or windows; an empty list for
    a section with every required line, each of its kind.
    """
    faults = []
    for line, value in lines.items():
        kind = SECTION_LINES.get(line)
        if kind is None:
            continue
        if not isinstance(value, kind) or (isinstance(value, bool) and kind is not bool):
            faults.append(f"{SECTION}.{line}: must be {KIND_WORDS[kind]}")
        elif isinstance(value, str) and not value.strip():
            faults.append(f"{SECTION}.{line}: is blank")
    faults += [f"{SECTION}.{line}: is required" for line in REQUIRED if line not in lines]
    if lines.get("authentication", "sql") not in SIGN_INS:
        faults.append(f"{SECTION}.authentication: must be sql or windows")
    return faults


# cm-kit reads and checks the module's section of its settings file with these.
APP_SECTIONS = {SECTION: (tuple(SECTION_LINES), check_section)}


def add_options(parser: argparse.ArgumentParser) -> None:
    """Add the options the CMDB's commands take before their noun."""
    parser.add_argument("--json", action="store_true", help="print the result as JSON")
    parser.add_argument("--version", action="version", version=f"cmdb {__version__}")


def add_nouns(nouns: Any, verb_dest: str = "verb") -> None:
    """Add the CMDB's nouns, each with its verbs, which the parsed arguments name verb_dest."""
    verb = nouns.add_parser(
        "start", help="add the cmdb section and the kit's model to the workspace"
    )
    verb.add_argument("--model", help="the kit's model folder")
    verb.add_argument("--server", help="the SQL Server")
    verb.add_argument("--database", help="the CM database's name")
    verb.add_argument("--port", type=int, help="the server's port, where it is not 1433")
    verb.add_argument("--user", default="", help="the SQL login")
    verb.add_argument(
        "--authentication", choices=SIGN_INS, help="sql, a SQL login, or windows, the account"
    )
    verb = nouns.add_parser("adopt", help="move an old CMDB workspace into this workspace")
    verb.add_argument("old", help="the old CMDB workspace's folder, with its settings.toml")
    verb.add_argument("--dry-run", action="store_true", help="print what it would move, move none")

    verbs = nouns.add_parser("tables", help="the tables the model needs").add_subparsers(
        dest=verb_dest, required=True
    )
    verbs.add_parser("plan", help="print the tables the model needs")
    verb = verbs.add_parser("script", help="write the script the database lacks")
    verb.add_argument("--empty", action="store_true", help="for an empty database, read none")
    verbs.add_parser("check", help="report what the database lacks or states otherwise")
    verb = verbs.add_parser("apply", help="create what the database lacks")
    verb.add_argument("--dry-run", action="store_true", help="print the statements, run none")
    verb.add_argument("--no-backup-check", action="store_true", help="skip the backup check")

    verbs = nouns.add_parser("records", help="the records in the data files").add_subparsers(
        dest=verb_dest, required=True
    )
    verb = verbs.add_parser("check", help="check the records against the model")
    verb.add_argument("--from", dest="source", help="a working set's folder; default the data")
    verb.add_argument(
        "--grades", action="store_true", help="also print each type's records by grade"
    )
    verb = verbs.add_parser("measures", help="print each team's measures of the collection")
    verb.add_argument("--from", dest="source", help="a working set's folder; default the data")
    verb = verbs.add_parser("approvals", help="list the software approvals that lapse soon")
    verb.add_argument("--expiring", required=True, help="the window, in days from today")
    verb.add_argument(
        "--missing", action="store_true", help="also list baseline versions with no approval"
    )
    verb.add_argument("--today", help="the day to count from, written 2026-11-15")
    verb.add_argument("--from", dest="source", help="a working set's folder; default the data")
    verb = verbs.add_parser("load", help="make the tables match the records")
    verb.add_argument("--dry-run", action="store_true", help="print the changes, make none")
    verb = verbs.add_parser("add", help="enter decision files by adding records only")
    verb.add_argument("--from", dest="source", required=True, help="the folder of decision files")
    verb.add_argument("--dry-run", action="store_true", help="show what it would add, add none")
    verb.add_argument("--no-backup-check", action="store_true", help="skip the backup check")

    verbs = nouns.add_parser(
        "sets", help="working sets: the database to files and back"
    ).add_subparsers(dest=verb_dest, required=True)
    verb = verbs.add_parser("export", help="write the database's records into a working set")
    verb.add_argument("--out", required=True, help="a new or empty folder")
    verb = verbs.add_parser("amend", help="bring the database to a working set")
    verb.add_argument("--from", dest="source", help="the working set; default the data files")
    verb.add_argument("--dry-run", action="store_true", help="print the changes, make none")
    verb.add_argument("--no-backup-check", action="store_true", help="skip the backup check")
    verb = verbs.add_parser("reconcile", help="compare each type's count with the database")
    verb.add_argument("--from", dest="source", required=True, help="the working set")
    verb = verbs.add_parser("round-trip", help="export, check, amend, and reconcile")
    verb.add_argument("--out", required=True, help="a new or empty folder")
    verb.add_argument("--no-backup-check", action="store_true", help="skip the backup check")

    verbs = nouns.add_parser(
        "cutover", help="the day the database became the master record"
    ).add_subparsers(dest=verb_dest)
    verb = verbs.add_parser("record", help="record the cutover")
    verb.add_argument("--by", required=True, help="who records it")
    verb.add_argument("--note", help="a note kept with it")
    verb.add_argument("--confirm", required=True, help="the database's name, typed back")
    verb = verbs.add_parser("clear", help="clear the cutover")
    verb.add_argument("--confirm", required=True, help="the database's name, typed back")

    verbs = nouns.add_parser(
        "attest", help="each team's confirmation of its records"
    ).add_subparsers(dest=verb_dest, required=True)
    verb = verbs.add_parser("list", help="list the records whose attestation is due")
    which = verb.add_mutually_exclusive_group(required=True)
    which.add_argument("--team", help="the team, as cm cmdb workbooks teams names it")
    which.add_argument("--types", nargs="+", help="the types to list")
    verb.add_argument("--from", dest="source", help="a working set's folder; default the data")

    verbs = nouns.add_parser("batch", help="a batch's sample check").add_subparsers(
        dest=verb_dest, required=True
    )
    verb = verbs.add_parser("sample", help="write a batch's sample for checking against sources")
    which = verb.add_mutually_exclusive_group(required=True)
    which.add_argument("--team", help="the team, as cm cmdb workbooks teams names it")
    which.add_argument("--types", nargs="+", help="the types of the batch")
    verb.add_argument("--name", help="the batch's name; default the team, or the types named")
    verb.add_argument("--out", required=True, help="the new sample workbook's file")
    verb.add_argument("--from", dest="source", help="a working set's folder; default the data")
    verb.add_argument("--limit", type=float, default=5.0, help="the percent wrong to find")
    verb.add_argument("--confidence", type=float, default=90.0, help="the percent confidence")
    verb.add_argument("--seed", type=int, help="the seed of an earlier draw, to draw it again")
    verb = verbs.add_parser("check", help="record a checked sample, and say if the batch passes")
    verb.add_argument("workbook", help="the checked sample workbook")
    verb.add_argument("--into", help="a working set's folder; default the data")

    verbs = nouns.add_parser(
        "workbooks", help="each team's workbook of the records it keeps"
    ).add_subparsers(dest=verb_dest, required=True)
    verbs.add_parser("teams", help="list each team with the types it keeps")
    verb = verbs.add_parser("write", help="write a team's workbook, or one of the types named")
    which = verb.add_mutually_exclusive_group(required=True)
    which.add_argument("--team", help="the team, as cm cmdb workbooks teams names it")
    which.add_argument("--types", nargs="+", help="the types to fill, in any order")
    verb.add_argument("--out", required=True, help="the new workbook's file")
    verb.add_argument("--from", dest="source", help="a working set's folder; default the data")
    verb.add_argument(
        "--attest", action="store_true", help="add the columns a team attests its records in"
    )
    verb = verbs.add_parser("read", help="take a returned workbook in")
    verb.add_argument("workbook", help="the returned workbook")
    verb.add_argument("--into", help="a working set's folder; default the data")
    verb.add_argument("--dry-run", action="store_true", help="print what it would take, write none")

    verbs = nouns.add_parser(
        "exchange", help="the files cm-kit reads, and its accounts read"
    ).add_subparsers(dest=verb_dest, required=True)
    verb = verbs.add_parser("write", help="write the sheets cm-kit loads from the records")
    verb.add_argument("--out", required=True, help="the exchange folder")
    verb.add_argument("--from", dest="source", help="a working set's folder; default the data")
    verb = verbs.add_parser("reviews", help="write cm-kit's reviews sheet as review reports")
    verb.add_argument("sheet", help="the reviews sheet, a CSV file")
    verb.add_argument("--into", help="a working set's folder; default the data")
    verb.add_argument("--dry-run", action="store_true", help="show what it would write, write none")
    verb = verbs.add_parser("people", help="propose person records from cm-kit's accounts")
    verb.add_argument("folder", help="the folder with cm-kit's account.csv and group_member.csv")
    verb.add_argument("--out", required=True, help="the new workbook's file")
    verb.add_argument("--from", dest="source", help="a working set's folder; default the data")

    verbs = nouns.add_parser(
        "library", help="the library records from cm-kit's output"
    ).add_subparsers(dest=verb_dest, required=True)
    verb = verbs.add_parser("media", help="write a release's media item from cm-kit's listing")
    verb.add_argument("item", help="the item's Name")
    verb.add_argument("listing", help="the file cm-kit's release verify wrote as JSON")
    verb.add_argument("sums", help="the release's SHA256SUMS.txt")
    verb.add_argument("--zip", required=True, help="the zip's name, as the sums file gives it")
    verb.add_argument("--version", required=True, help="the release's Version record")
    verb.add_argument("--location", required=True, help="the media's place in the library")
    verb.add_argument("--dry-run", action="store_true", help="print what would be written")
    verb = verbs.add_parser("receipt", help="write a received item and its receipt")
    verb.add_argument("reference", help="the receipt's reference, as cm-kit gave it")
    verb.add_argument("receipts", help="the file cm-kit's transfer receipts wrote as JSON")
    verb.add_argument("items", help="the file of the receipt's files cm-kit wrote as JSON")
    verb.add_argument("--item", required=True, help="the item's Name")
    verb.add_argument("--type", default="Product Media", help="the item's Library Item Type")
    verb.add_argument("--version", required=True, help="the item's Version record")
    verb.add_argument("--location", required=True, help="the item's place in the library")
    verb.add_argument("--dry-run", action="store_true", help="print what would be written")

    verbs = nouns.add_parser("model", help="the schema files").add_subparsers(
        dest=verb_dest, required=True
    )
    verb = verbs.add_parser("describe", help="write a page of the named types")
    verb.add_argument("--types", nargs="+", required=True, help="the types to describe")
    verb.add_argument("--out", required=True, help="the page's file")
    verbs.add_parser("check", help="report the faults in the schema files")
    verbs.add_parser("mapping", help="print the UAF Mapping section of Record Types")
    verb = verbs.add_parser("upgrade", help="take the workspace's model to the installed kit's")
    verb.add_argument("--dry-run", action="store_true", help="show what it would add, change none")

    verbs = nouns.add_parser(
        "trial", help="a trial of the schema against a set of source files"
    ).add_subparsers(dest=verb_dest, required=True)
    verb = verbs.add_parser("gaps", help="list the attributes the trial's records leave unstated")
    verb.add_argument("--from", dest="source", required=True, help="the trial's data folder")
    verb.add_argument("--types", nargs="+", required=True, help="the types the trial covers")
    verbs.add_parser("text", help="write each file in trial\\files as numbered text")
    verb = verbs.add_parser(
        "tables", help="write trial\\tables.xlsx: each table's layout, and a map"
    )
    which = verb.add_mutually_exclusive_group(required=True)
    which.add_argument("--team", help="the team, as cm cmdb workbooks teams names it")
    which.add_argument("--types", nargs="+", help="the types the map may name")
    verbs.add_parser("rows", help="make the records the map gives into trial\\data")
    verbs.add_parser("check", help="list each value of trial\\data not on the lines it cites")
    verb = verbs.add_parser("prompt", help="write the prompt Codex reads for one document")
    verb.add_argument("file", help="the document, as it is under trial\\files")
    which = verb.add_mutually_exclusive_group(required=True)
    which.add_argument("--team", help="the team, as cm cmdb workbooks teams names it")
    which.add_argument("--types", nargs="+", help="the types to draft")
    verb.add_argument("--second", action="store_true", help="write the prompt for a second reading")
    verb.add_argument(
        "--lines", type=int, default=250, help="the most document lines a prompt's part has"
    )
    verb.add_argument(
        "--no-examples", action="store_true", help="leave the worked examples out of the prompt"
    )
    verb = verbs.add_parser("alike", help="list the Names of a type that are likely one thing")
    verb.add_argument("--types", nargs="+", help="the types to compare; default every type")
    verb = verbs.add_parser("take", help="take Codex's answer for one document into trial\\data")
    verb.add_argument("file", help="the document, as it is under trial\\files")

    nouns.add_parser("backup", help="back up the database and verify the backup")
    verb = nouns.add_parser("rebuild", help="drop the cm tables, build them, and load the records")
    verb.add_argument("--confirm", required=True, help="the database's name, typed back")


def add_verbs(verbs: Any) -> dict[str, str]:
    """Add the CMDB's nouns as the cmdb module's verbs, and return the handler of each."""
    add_nouns(verbs, verb_dest="cmdb_verb")
    return dict.fromkeys(verbs.choices, HANDLER)


def reads(noun: str, verb: str | None) -> bool:
    """Return whether a command only reads the workspace, so it takes the lock shared."""
    return (noun, verb) in READS


def shared(args: argparse.Namespace) -> bool:
    """Return whether a cm cmdb command takes the lock shared, where the noun is cm's verb."""
    return reads(args.verb, getattr(args, "cmdb_verb", None))
