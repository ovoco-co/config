"""The command: parses arguments, calls one function per verb, prints the result."""

import argparse
import json
import os
import sqlite3
import sys
from collections.abc import Callable
from contextlib import AbstractContextManager, nullcontext
from dataclasses import asdict, fields
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from kitcore import pin as kitpin
from kitcore.formats import FormatFault
from kitcore.lock import LockTimeout, WorkspaceLock
from kitcore.pin import BadPin

from cmkit import (
    __version__,
    branching,
    extensions,
    output,
    settings,
    settings_check,
    settings_show,
    table,
    wheel_cleanup,
)
from cmkit import pin as pin_module
from cmkit import workspace as workspace_module
from cmkit.ado import Client, CredentialRefused, NoWorkItemType, ServerError, Unreachable
from cmkit.change import listing as change_listing
from cmkit.change import show
from cmkit.document import command as document_command
from cmkit.document import submissions
from cmkit.errors import Failure
from cmkit.excerpt import command as excerpt_command
from cmkit.governance import approvals as governance_approvals
from cmkit.governance import command as governance_command
from cmkit.governance import measures as governance_measures
from cmkit.governance import settle
from cmkit.install import command as install_command
from cmkit.intake import convert, create, export, listing
from cmkit.pipeline import atc as pipeline_atc
from cmkit.pipeline import audit as pipeline_audit
from cmkit.pipeline import create as pipeline_create
from cmkit.pipeline import gate, link, release_check, template
from cmkit.pipeline import policies as pipeline_policies
from cmkit.project import setup as project_setup
from cmkit.record import export as record_export
from cmkit.record import fields as record_fields
from cmkit.record import find as record_find
from cmkit.record import join as record_join
from cmkit.record import (
    load_code,
    load_files,
    load_objectives,
    load_people,
    load_tags,
    load_work_items,
    manual,
    model,
    restart,
    start,
    store,
    types,
    walk,
)
from cmkit.release import baseline as release_baseline
from cmkit.release import command as release_command
from cmkit.service import command as service_command
from cmkit.status import changes as status_changes
from cmkit.status import command as status_command
from cmkit.status import commitment as status_commitment
from cmkit.status import delivery as status_delivery
from cmkit.status import design as status_design
from cmkit.status import engineering as status_engineering
from cmkit.status import evidence as status_evidence
from cmkit.status import lines as status_lines
from cmkit.status import matrix as status_matrix
from cmkit.status import metrics as status_metrics
from cmkit.status import moment as status_moment
from cmkit.status import parents as status_parents
from cmkit.status import predictability as status_predictability
from cmkit.status import problems as status_problems
from cmkit.status import quality as status_quality
from cmkit.status import requirement_changes as status_requirement_changes
from cmkit.status import reviews as status_reviews
from cmkit.status import screening as status_screening
from cmkit.status import trace_command, traces
from cmkit.transfer import command as transfer_command
from cmkit.warehouse import command as warehouse_command

DESCRIPTION = (
    "cm keeps the configuration management record from the systems developers already use."
)


COMMANDS = [
    ("record start", "write the settings file from its values and create the store"),
    ("settings show --repository <name>", "show a repository's settings and their files"),
    ("settings check", "audit each repository's settings against the app's"),
    (
        "workspace upgrade [--kit <version>] [--dry-run]",
        "back up, move the store to the latest format, and pin the kit",
    ),
    ("workspace environment", "build the environment of the kit the workspace pins"),
    ("record resume [--run]", "list the steps done and name the next, or run it"),
    ("record restart [--yes] [--dry-run]", "empty the store's rows and the output folder"),
    ("record create", "create the record store in the workspace folder"),
    ("record status", "count the rows of each record type"),
    ("record join <earlier-workspace> [--dry-run]", "copy an earlier workspace's records in"),
    ("record types", "list the record types and their fields"),
    ("record find <file-or-sha256>", "name the records a file or its checksum is"),
    ("record fields <work-item-type>", "list a work item type's fields on the server"),
    ("record model", "write the kit's modules and record types for a modeling tool"),
    ("record manual <docs>", "write the manual with your values beside each command"),
    ("record export", "write the records as CSV files for the warehouse"),
    ("record load work-items", "load the work items from the work tracking server"),
    (
        "record load code",
        "load the commits and pull requests of each repository's integration branch",
    ),
    ("intake convert <export>", "record the change requests of an export"),
    ("intake create", "create a Feature and its branch for each change request"),
    ("intake list", "list the change requests with their approval"),
    ("change list", "list the integration branch's commits with their status"),
    ("change show <id>", "show a change's pull requests, votes, and commits"),
    (
        "pipeline gate [--repository <repository>]",
        "stop a build whose commit is not tied to an approved change",
    ),
    (
        "pipeline release-check [--tag <tag>]",
        "stop a media build of a release that may not ship or is not confirmed",
    ),
    (
        "pipeline link [--repository <repository>]",
        "link a pull request to the change its branch names",
    ),
    ("pipeline collect", "load ATC's run records from the evidence store"),
    ("pipeline runs", "list the ATC runs and check their evidence"),
    (
        "pipeline audit [--repository <repository>]",
        "report the review and the finding of each completed pull request",
    ),
    ("pipeline policies", "check the integration branch's policies against the settings file"),
    (
        "pipeline template [--media]",
        "print the pipeline definition that runs the link and the gate, or the release check",
    ),
    (
        "pipeline create [--repository <repository>]",
        "make the pull request pipeline on its file and grant it its pool",
    ),
    ("project setup", "add the states, fields, types, and rule the settings file needs"),
    ("record load tags", "load each repository's tags and the commits each tag reaches"),
    (
        "record load files",
        "load the files each commit on the code section's integration branch changed",
    ),
    ("release list", "list the tags as releases with their types"),
    ("release contents <tag>", "list the changes a release installs since the one before"),
    ("release audit <tag>", "judge each commit a release adds, and exit 1 on a failure"),
    ("install expect <file>", "load the sheet of what each site system should run"),
    ("install report <file>", "load a table of install reports"),
    ("install list", "list the installs, newest first"),
    ("install compare", "compare what each site system should run with what it runs"),
    ("document register <sheet>", "register approved revisions with a checksum of each file"),
    ("document verify", "check each registered file against its checksum"),
    ("document reviews <sheet>", "load the reviews of document revisions"),
    ("document list", "list the revisions with the state of their reviews"),
    ("document cdrls <sheet>", "load the CDRL list CMDB-kit's exchange writes"),
    ("document submissions <sheet>", "load the sheet of deliverable submissions"),
    ("document deliveries", "report the status of each deliverable"),
    ("document bundle <tag>", "build a Git bundle of a release tag for delivery"),
    ("document bundles", "list the bundles and check each file"),
    ("transfer request <folder>", "list a folder's files with their hashes and ask to move them"),
    ("transfer approve <reference>", "approve a requested transfer's batch"),
    ("transfer receive <manifest> <folder>", "check the arrived items against the manifest"),
    ("transfer list", "list the transfers"),
    ("transfer receipt <folder>", "record software received from another organization"),
    ("transfer receipts", "list the receipts"),
    ("transfer show <reference>", "show a transfer's items with their hashes"),
    ("excerpt map <sheet>", "load the file to component map"),
    ("excerpt interfaces <sheet>", "load the interfaces with the component on each side"),
    ("excerpt components <id>", "list the components and interfaces a change touched"),
    ("excerpt mark <id> <component>", "mark a component or an interface as not affected"),
    ("excerpt check <tag>", "check each change of a release for its component list"),
    ("service register <sheet>", "load the register of shared services"),
    ("service list", "list the shared services"),
    ("service support", "list the services whose support ended or ends soon"),
    ("service impact <service>", "list the services a change to one service reaches"),
    ("service requests", "check the service requests and changes the work item load stored"),
    ("governance findings <tag>", "list a release's findings and whether it may ship"),
    ("governance assign <tag> <commit>", "record a finding's owner and due date"),
    ("governance accept <tag> <commit>", "record a person's acceptance of a finding"),
    ("governance approvals", "list the approvals the record has"),
    (
        "governance control [--repository <repository>]",
        "record or print the day the rule governs a repository's integration branch from",
    ),
    (
        "governance settle <commit> [--repository <repository>]",
        "propose an acceptance of a flagged commit on a repository's integration branch",
    ),
    (
        "governance settle --from <from-commit> --through <through-commit>",
        "propose an acceptance of the flagged commits of a run",
    ),
    (
        "governance settle <acceptance-id> --approve",
        "record an acceptance's disposition, its new due day, or its withdrawal",
    ),
    (
        "governance settled [--repository <repository>]",
        "list the acceptances on a repository's integration branch",
    ),
    (
        "governance measures <tag> [--trend]",
        "print a release's governance measures, or each release's flagged commits and findings",
    ),
    (
        "governance close <tag> [--repository <repository>]",
        "close an audited release, so the gate judges only the commits after it",
    ),
    (
        "governance decisions [--repository <repository>]",
        "write the decisions of a repository's integration branch to the file a build reads",
    ),
    ("release media <tag> <folder>", "record a release's media with a hash of each file"),
    ("release verify <tag> <folder>", "compare a copy of the media with the record"),
    ("release scans <tag> <sheet>", "load a release's scan results"),
    ("release exception <tag>", "record an exception to a release's scan findings"),
    ("release confirm <tag>", "confirm a release's baseline, once its findings let it ship"),
    (
        "release problems <tag> [--area <area-path>] [--again --by <name> --reason <reason>]",
        "declare the problems a release ships with, once, and read them",
    ),
    ("release values <release-values-file>", "load the CMDB's values of each release's SVD"),
    ("release svd <tag>", "write a release's Software Version Description from the records"),
    ("release sbom <tag> [<sbom-file>]", "record a release's software bill of materials"),
    (
        "release sbom <tag> --compare <earlier-tag>",
        "list the packages added, removed, and changed since the earlier release",
    ),
    ("release sbom <tag> --check", "compare the packages with the CMDB's product version"),
    ("release sbom <tag> --media", "compare the files the bill of materials lists with the media"),
    ("release promote <tag>", "record the promotion decision for a release"),
    ("release status <tag>", "print the state of a release's scans, media, and promotion"),
    (
        "release design <tag> --database <database> --side designed|delivered",
        "read one side of a database's design and keep it for the release",
    ),
    (
        "release design-check <tag> --database <database>",
        "compare the design and delivered databases of a release",
    ),
    (
        "release design-audit <tag> --database <database>",
        "credit each change of a release's database design to the change that asked for it",
    ),
    ("status changes", "report the state, approval, and work of each change"),
    ("status approved", "list the approved changes, oldest approval first"),
    ("status planned --iteration <iteration-path>", "list the changes planned for an iteration"),
    ("status design-documents", "list the Features that name no design document"),
    (
        "status lines --release <tag> | --period <from>:<to>",
        "count the source lines a release or a period changed, by language",
    ),
    (
        "status metrics --iteration <iteration-path> | --period <from>:<to> [--area <area-path>]",
        "count an iteration's or a period's work metrics from the warehouse",
    ),
    (
        "status engineering --iteration <iteration-path> | --period <from>:<to>"
        " [--repository <name>]",
        "count the peer review, build health, and test coverage metrics from the warehouse",
    ),
    (
        "status delivery --iteration <iteration-path> | --period <from>:<to>",
        "count the releases, their failures, the lead time to the sites, and the deliverables",
    ),
    (
        "status release-quality --iteration <iteration-path> | --period <from>:<to>",
        "count the releases' security and database findings and the sites' releases",
    ),
    (
        "status commitment --pi <increment> [--area <area-path>]",
        "list the Features a program increment committed to, from the warehouse",
    ),
    (
        "status predictability --pi <increment> [--area <area-path>]",
        "count each team's PI predictability from the objectives in the warehouse",
    ),
    (
        "status problems [--area <area-path>]",
        "list the problems with their state, priority, and releases, from the warehouse",
    ),
    (
        "status pareto [--release <release>] [--area <area-path>]",
        "count the problems by cause, largest first, from the warehouse",
    ),
    (
        "status screening [--since <day>] [--area <area-path>]",
        "screen the open problems for non-conformance and corrective action, from the warehouse",
    ),
    ("status reviews", "report the votes on each completed pull request"),
    ("status evidence <deliverable>", "assemble the evidence behind a deliverable"),
    ("status unimplemented <tag>", "list the requirements a release's ATC runs found no code for"),
    ("status test-trace <tag>", "list each requirement of a release with its tests and results"),
    ("status requirements-trace <tag>", "trace each change of a release to its requirements"),
    ("status matrix <tag>", "write the traceability matrix of a release"),
    (
        "status requirement-changes <tag>",
        "list a release's requirement changes with the change request of each",
    ),
    (
        "status parents [<tag>] [--repository <repository>]",
        "list each requirement's parent paragraph in a specification",
    ),
    ("warehouse tables plan", "print the warehouse's tables, planned from the CM tables"),
    ("warehouse tables script", "write the script the warehouse database lacks"),
    ("warehouse tables check", "report what the warehouse database lacks or states otherwise"),
    ("warehouse tables apply", "create what the warehouse database lacks"),
    ("warehouse dimensions", "bring the dimensions to the CM tables, keeping their history"),
    ("warehouse facts --from <folder>", "load the changes and the installs from the record export"),
    ("warehouse control", "print each loader's last run in the warehouse"),
    ("warehouse settings --server <server> --cm-database <database>", "add the warehouse section"),
]


def _commands_text() -> str:
    width = max(len(name) for name, _ in COMMANDS)
    lines = ["commands:"] + [f"  cm {name.ljust(width)}  {help}" for name, help in COMMANDS]
    return "\n".join(lines)


class _Parser(argparse.ArgumentParser):
    """A parser that takes each option by its whole name alone, as the pinned run reads it."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        kwargs["allow_abbrev"] = False
        super().__init__(*args, **kwargs)


def _parser() -> argparse.ArgumentParser:
    parser = _Parser(
        prog="cm",
        description=DESCRIPTION,
        epilog=_commands_text(),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--version", action="version", version=f"cm {__version__}")
    parser.add_argument(
        "--workspace", help="the workspace folder; default CM_WORKSPACE or the current folder"
    )
    parser.add_argument("--json", action="store_true", help="print results as JSON")
    parser.add_argument(
        "--project",
        dest="scope_project",
        help="report on one project's repositories and work items alone",
    )
    nouns = parser.add_subparsers(dest="noun", metavar="<module>")
    record = nouns.add_parser("record", help="the record store and its loaders")
    verbs = record.add_subparsers(dest="verb", metavar="<verb>", required=True)
    started = verbs.add_parser(
        "start", help="write the settings file from its values and create the store"
    )
    started.add_argument("--name", help="the workspace's name, by default the folder's")
    started.add_argument("--network", help="the network this folder is on, by default local")
    started.add_argument(
        "--clone",
        action="append",
        default=[],
        help="a clone of a repository to read the server from; once for each repository",
    )
    started.add_argument("--collection", help="the collection's address on the server")
    started.add_argument("--project", help="the project the work items are in")
    started.add_argument("--token-variable", help="the variable the token is in")
    started.add_argument(
        "--repository",
        action="append",
        default=[],
        help="a repository with no clone, as <name>=<integration-branch>, once for each;"
        " or one repository's name, with --integration-branch",
    )
    started.add_argument("--integration-branch", help="the branch pull requests complete into")
    started.add_argument("--dry-run", action="store_true", help="print what it would make")
    resumed = verbs.add_parser("resume", help="list the steps done and name the next")
    resumed.add_argument("--run", action="store_true", help="run the next step's command")
    restarted = verbs.add_parser("restart", help="empty the store's rows and the output folder")
    restarted.add_argument("--yes", action="store_true", help="empty without the question")
    restarted.add_argument("--dry-run", action="store_true", help="print the list alone")
    verbs.add_parser("create", help="create the record store in the workspace folder")
    verbs.add_parser("status", help="count the rows of each record type")
    joining = verbs.add_parser("join", help="copy an earlier workspace's records into the store")
    joining.add_argument("earlier", help="the earlier workspace's folder")
    joining.add_argument("--dry-run", action="store_true", help="name the counts, write nothing")
    kinds = verbs.add_parser("types", help="list the record types and their fields")
    kinds.add_argument("--markdown", action="store_true", help="print the records reference page")
    looked = verbs.add_parser("find", help="name the records a file or a checksum is")
    looked.add_argument("value", metavar="<file-or-sha256>", help="a file, or its SHA-256")
    named = verbs.add_parser("fields", help="list a work item type's fields on the server")
    named.add_argument("type", metavar="<work-item-type>", help="the type, such as Feature")
    verbs.add_parser("model", help="write the model files for a modeling tool")
    filled = verbs.add_parser("manual", help="write the manual with your values")
    filled.add_argument("docs", metavar="<docs-folder>", help="the kit's docs folder")
    filled.add_argument(
        "--with",
        dest="others",
        action="append",
        default=[],
        metavar="<docs-folder>",
        help="another kit's docs folder to add to the manual, such as CMDB-kit's",
    )
    exported = verbs.add_parser(
        "export", help="write the records as CSV files for the warehouse, in the output folder"
    )
    exported.add_argument(
        "--type", action="append", default=[], help="a record type to write; default every one"
    )
    load = verbs.add_parser("load", help="load records from a system the team uses")
    load.add_argument(
        "loader",
        choices=["work-items", "code", "tags", "files", "objectives", "people"],
        help="which loader to run",
    )
    load.add_argument("sheet", nargs="?", help="objectives only: the release train's sheet")
    load.add_argument(
        "--repository", help="files only: a repository the settings file lists; default its default"
    )
    load.add_argument(
        "--dry-run", action="store_true", help="print what would be written and write nothing"
    )
    load.add_argument(
        "--reload",
        action="store_true",
        help="work-items only: read each revision again and fill the values the store lacks",
    )
    intake = nouns.add_parser("intake", help="change requests from the export to approved Features")
    intake_verbs = intake.add_subparsers(dest="verb", metavar="<verb>", required=True)
    convert_parser = intake_verbs.add_parser(
        "convert", help="record the change requests of an export"
    )
    convert_parser.add_argument("export", help="the export folder, one document per change request")
    convert_parser.add_argument(
        "--dry-run", action="store_true", help="print the report and write nothing"
    )
    convert_parser.add_argument(
        "--repository",
        help="the repository the change requests are work on; default the one whose clone"
        " the export folder is in",
    )
    create_parser = intake_verbs.add_parser("create", help="create Features and branches")
    create_parser.add_argument(
        "--dry-run", action="store_true", help="print the plan and send no create"
    )
    create_parser.add_argument(
        "--repository", help="the repository to branch in; default the settings file's default"
    )
    intake_verbs.add_parser("list", help="list the change requests with their approval")
    change = nouns.add_parser(
        "change", help="what each commit on the integration branch is tied to"
    )
    change_verbs = change.add_subparsers(dest="verb", metavar="<verb>", required=True)
    change_list = change_verbs.add_parser(
        "list", help="list the branch's commits with their status"
    )
    change_list.add_argument(
        "--repository",
        help="list this repository's integration branch in place of the code section's",
    )
    show_parser = change_verbs.add_parser("show", help="show one change")
    show_parser.add_argument("id", type=int, help="the change's work item id")
    settings_noun = nouns.add_parser("settings", help="the settings files")
    settings_verbs = settings_noun.add_subparsers(dest="verb", metavar="<verb>", required=True)
    settings_verbs.add_parser("check", help="audit each repository's settings against the app's")
    showing = settings_verbs.add_parser("show", help="show a repository's settings")
    showing.add_argument("--repository", required=True, help="the repository to show")
    workspace_noun = nouns.add_parser("workspace", help="the workspace folder and its upgrade")
    workspace_verbs = workspace_noun.add_subparsers(dest="verb", metavar="<verb>", required=True)
    upgrading = workspace_verbs.add_parser(
        "upgrade", help="back up, move the store to the latest format, and pin the kit"
    )
    upgrading.add_argument(
        "--dry-run", action="store_true", help="list each change and leave the workspace as it is"
    )
    upgrading.add_argument("--kit", help="the cm-kit version to upgrade to, from the wheel folder")
    upgrading.add_argument("--wheels", help="the wheel folder; default the local file's kit.wheels")
    building = workspace_verbs.add_parser(
        "environment", help="build the environment of the kit the workspace pins"
    )
    building.add_argument("--wheels", help="the wheel folder; default the local file's kit.wheels")
    cleaning = workspace_verbs.add_parser(
        "wheels", help="list the wheels that no pin uses, and delete them with --delete"
    )
    cleaning.add_argument("--delete", action="store_true", help="delete the unused wheels")
    cleaning.add_argument("--wheels", help="the wheel folder; default the local file's kit.wheels")
    cleaning.add_argument(
        "--folder",
        action="append",
        default=[],
        help="another wheel folder, of which the newest of each package is kept",
    )
    pipeline = nouns.add_parser("pipeline", help="the steps a pipeline runs")
    pipeline_verbs = pipeline.add_subparsers(dest="verb", metavar="<verb>", required=True)
    gate_parser = pipeline_verbs.add_parser(
        "gate", help="judge the built commit and exit 1 to stop"
    )
    gate_parser.add_argument("--commit", help="the commit; default BUILD_SOURCEVERSION")
    gate_parser.add_argument("--no-load", action="store_true", help="judge from the store as it is")
    gate_parser.add_argument(
        "--stop", action="store_true", help="stop on a flagged commit inside a report period too"
    )
    gate_parser.add_argument(
        "--repository", help="the repository to judge; default BUILD_REPOSITORY_NAME in a build"
    )
    checked = pipeline_verbs.add_parser(
        "release-check", help="judge the release of the build's tag and exit 1 to stop"
    )
    checked.add_argument("--tag", help="the release's tag; default from BUILD_SOURCEBRANCH")
    checked.add_argument("--no-load", action="store_true", help="judge from the store as it is")
    link_parser = pipeline_verbs.add_parser("link", help="link a pull request to its change")
    link_parser.add_argument("--pull-request", type=int, required=True, help="the pull request id")
    link_parser.add_argument("--dry-run", action="store_true", help="print what would be linked")
    link_parser.add_argument(
        "--repository",
        help="the pull request's repository; default BUILD_REPOSITORY_NAME in a build",
    )
    taken = pipeline_verbs.add_parser(
        "decisions", help="take the decisions file from the integration branch"
    )
    taken.add_argument(
        "--repository", help="the build's repository; default BUILD_REPOSITORY_NAME in a build"
    )
    audited = pipeline_verbs.add_parser("audit", help="audit the completed pull requests")
    made = pipeline_verbs.add_parser("create", help="make the pull request pipeline")
    made.add_argument("--branch", required=True, help="the branch with cm-pipeline.yml")
    made.add_argument("--write", action="store_true", help="make what is absent")
    made.add_argument("--file", default="cm-pipeline.yml", help="the pipeline file")
    made.add_argument("--name", help="the pipeline's name; default the policies section's")
    made.add_argument(
        "--repository", help="the repository whose pipeline to make; default the code section's"
    )
    checked = pipeline_verbs.add_parser("policies", help="check the integration branch's policies")
    checked.add_argument("--write", action="store_true", help="add the absent policies")
    collected = pipeline_verbs.add_parser("collect", help="load ATC's run records")
    collected.add_argument("--dry-run", action="store_true", help="report and write nothing")
    collected.add_argument(
        "--reload", action="store_true", help="read the evidence of each stored run again"
    )
    ran = pipeline_verbs.add_parser("runs", help="list the ATC runs")
    ran.add_argument("--verify", action="store_true", help="check each run's evidence files")
    templated = pipeline_verbs.add_parser("template", help="print the pipeline definition")
    templated.add_argument(
        "--compliance",
        action="store_true",
        help="print the compliance stage for the settings repository",
    )
    templated.add_argument(
        "--agent",
        choices=["linux", "windows"],
        default="linux",
        help="the operating system of the build agent",
    )
    templated.add_argument(
        "--media", action="store_true", help="the media build a release tag starts"
    )
    templated.add_argument(
        "--repository",
        help="the repository whose release and protected branches start the build too",
    )
    release = nouns.add_parser("release", help="the releases, read from the tags in the store")
    release_verbs = release.add_subparsers(dest="verb", metavar="<verb>", required=True)
    release_verbs.add_parser("list", help="list the tags as releases")
    for verb, text in (
        ("contents", "list the changes a release installs"),
        ("audit", "judge each commit a release adds"),
    ):
        tagged = release_verbs.add_parser(verb, help=text)
        tagged.add_argument("tag", help="the release's tag")
        tagged.add_argument("--since", help="the earlier release's tag")
        if verb == "contents":
            tagged.add_argument(
                "--files", action="store_true", help="one row per change and file it altered"
            )
        else:
            tagged.add_argument(
                "--iteration", help="compare with the changes planned for the iteration path"
            )
    install = nouns.add_parser("install", help="what the sites should run and what they run")
    install_verbs = install.add_subparsers(dest="verb", metavar="<verb>", required=True)
    for verb, text in (
        ("expect", "load the sheet of what each site system should run"),
        ("report", "load a table of install reports"),
    ):
        filed = install_verbs.add_parser(verb, help=text)
        filed.add_argument("file", help="the CSV file")
        filed.add_argument("--dry-run", action="store_true", help="print the report, write nothing")
    listed = install_verbs.add_parser("list", help="list the installs")
    listed.add_argument("--site", help="list the installs at this site")
    compared = install_verbs.add_parser("compare", help="compare expected with installed")
    compared.add_argument("--all", action="store_true", help="list the matching site systems too")
    document = nouns.add_parser("document", help="controlled documents and their deliveries")
    document_verbs = document.add_subparsers(dest="verb", metavar="<verb>", required=True)
    for verb, text in (
        ("register", "register approved revisions from a sheet"),
        ("reviews", "load reviews from a sheet"),
        ("cdrls", "load the CDRL list"),
        ("submissions", "load the submissions sheet"),
    ):
        sheeted = document_verbs.add_parser(verb, help=text)
        sheeted.add_argument("file", help="the CSV file")
        sheeted.add_argument(
            "--dry-run", action="store_true", help="print the report, write nothing"
        )
    document_verbs.add_parser("verify", help="check the registered files")
    documents = document_verbs.add_parser("list", help="list the revisions")
    documents.add_argument(
        "--latest", action="store_true", help="list each document's latest revision"
    )
    delivered = document_verbs.add_parser("deliveries", help="report the delivery status")
    delivered.add_argument(
        "--contract", help="list this contract's deliverables, or all; default the settings file's"
    )
    bundling = document_verbs.add_parser("bundle", help="build a Git bundle of a release tag")
    bundling.add_argument("tag", help="the release's tag")
    bundling.add_argument("--repository", required=True, help="the folder of a clone with the tag")
    bundling.add_argument("--dry-run", action="store_true", help="check, write nothing")
    document_verbs.add_parser("bundles", help="list the bundles")
    transfer = nouns.add_parser("transfer", help="transfers between the networks")
    transfer_verbs = transfer.add_subparsers(dest="verb", metavar="<verb>", required=True)
    asked = transfer_verbs.add_parser("request", help="request a transfer of a folder's files")
    asked.add_argument("folder", help="the folder with the items to move")
    for option, text in (
        ("--direction", "the direction of the move, in your own words"),
        ("--requester", "who asks for the transfer"),
        ("--reviewer", "who read the material; never the requester"),
        ("--media", "the media the items move on"),
        ("--classification", "the classification of the batch"),
    ):
        asked.add_argument(option, required=True, help=text)
    asked.add_argument("--dry-run", action="store_true", help="print the items, write nothing")
    approved = transfer_verbs.add_parser("approve", help="approve a requested transfer")
    approved.add_argument("reference", help="the transfer's reference")
    approved.add_argument("--agent", required=True, help="the data transfer agent")
    approved.add_argument("--dry-run", action="store_true", help="check, write nothing")
    arrived = transfer_verbs.add_parser("receive", help="check the items on arrival")
    arrived.add_argument("manifest", help="the manifest file that came with the items")
    arrived.add_argument("folder", help="the folder the items arrived in")
    arrived.add_argument("--received-by", required=True, help="who checked the items")
    arrived.add_argument("--dry-run", action="store_true", help="print the check, write nothing")
    transfer_verbs.add_parser("list", help="list the transfers")
    taken = transfer_verbs.add_parser("receipt", help="record a receipt of software")
    taken.add_argument("folder", help="the folder with the received files")
    taken.add_argument("--sender", required=True, help="who sent the software")
    taken.add_argument("--received-by", required=True, help="who received it")
    taken.add_argument("--accepted-against", required=True, help="what it was accepted against")
    taken.add_argument("--check", action="append", default=[], help="an intake check made")
    taken.add_argument("--exception", default="", help="an exception to the checks")
    taken.add_argument("--authorized-by", default="", help="who authorized the exception")
    taken.add_argument("--dry-run", action="store_true", help="print the items, write nothing")
    receipted = transfer_verbs.add_parser("receipts", help="list the receipts")
    receipted.add_argument("--reference", help="list one receipt's files")
    transferred = transfer_verbs.add_parser("show", help="show one transfer")
    transferred.add_argument("reference", help="the transfer's reference")
    excerpt = nouns.add_parser("excerpt", help="the components a change touched")
    excerpt_verbs = excerpt.add_subparsers(dest="verb", metavar="<verb>", required=True)
    for verb, text in (
        ("map", "load the file to component map"),
        ("interfaces", "load the interfaces"),
    ):
        mapped = excerpt_verbs.add_parser(verb, help=text)
        mapped.add_argument("file", help="the CSV file")
        mapped.add_argument(
            "--dry-run", action="store_true", help="print the report, write nothing"
        )
    listed_parts = excerpt_verbs.add_parser("components", help="list a change's components")
    listed_parts.add_argument("id", type=int, help="the change's work item id")
    marked = excerpt_verbs.add_parser(
        "mark", help="mark a component or an interface as not affected"
    )
    marked.add_argument("id", type=int, help="the change's work item id")
    marked.add_argument("component", help="the component's or the interface's name")
    marked.add_argument("--reason", help="why the change does not affect it")
    marked.add_argument("--by", help="who marks it")
    marked.add_argument("--clear", action="store_true", help="remove the mark")
    checked = excerpt_verbs.add_parser("check", help="check a release's changes")
    checked.add_argument("tag", help="the release's tag")
    checked.add_argument("--since", help="the earlier release's tag")
    service = nouns.add_parser("service", help="the shared services and their requests")
    service_verbs = service.add_subparsers(dest="verb", metavar="<verb>", required=True)
    serviced = service_verbs.add_parser("register", help="load the services sheet")
    serviced.add_argument("file", help="the CSV file")
    serviced.add_argument("--dry-run", action="store_true", help="print the report, write nothing")
    service_verbs.add_parser("list", help="list the services")
    supported = service_verbs.add_parser("support", help="list services near the end of support")
    supported.add_argument("--days", type=int, default=90, help="how many days ahead to look")
    reached = service_verbs.add_parser("impact", help="list the services a change reaches")
    reached.add_argument("service", help="the service's name")
    service_verbs.add_parser("requests", help="check the requests and changes")
    governance = nouns.add_parser("governance", help="findings, acceptances, and approvals")
    governance_verbs = governance.add_subparsers(dest="verb", metavar="<verb>", required=True)
    found = governance_verbs.add_parser("findings", help="list a release's findings")
    found.add_argument("tag", help="the release's tag")
    found.add_argument("--since", help="the earlier release's tag")
    owned = governance_verbs.add_parser("assign", help="give a finding an owner and a due date")
    accepted = governance_verbs.add_parser("accept", help="record the acceptance of a finding")
    for decided in (owned, accepted):
        decided.add_argument("tag", help="the release's tag")
        decided.add_argument("commit", help="the commit, as the audit prints it")
        decided.add_argument("--since", help="the earlier release's tag")
        decided.add_argument("--dry-run", action="store_true", help="check, write nothing")
    owned.add_argument("--owner", required=True, help="who owns the finding")
    owned.add_argument("--due", required=True, help="the day it is due, as year-month-day")
    accepted.add_argument("--by", help="who accepts the finding")
    accepted.add_argument("--reason", help="why it is accepted")
    accepted.add_argument("--withdraw", action="store_true", help="remove the acceptance")
    ruled = governance_verbs.add_parser(
        "control",
        help="record or print the control change of a repository's integration branch",
    )
    ruled.add_argument("day", nargs="?", help="the first day the rule governs, as year-month-day")
    ruled.add_argument("--commit", help="the converted branch's control commit, in place of a day")
    ruled.add_argument(
        "--tag", help="the tag of a release audited before the kit, in place of a day"
    )
    ruled.add_argument("--audit", help="where the record of that release's audit is kept")
    ruled.add_argument("--plan", help="the part of the CM plan that names the control milestone")
    ruled.add_argument("--by", help="who decided the day, or who withdraws")
    ruled.add_argument("--reason", help="why the day was chosen, or why it is withdrawn")
    ruled.add_argument(
        "--withdraw",
        action="store_true",
        help="withdraw the control commit or the control release, keeping its record",
    )
    ruled.add_argument("--dry-run", action="store_true", help="check, write nothing")
    settled = governance_verbs.add_parser(
        "settle", help="accept a commit the gate judges in a repository"
    )
    settled.add_argument(
        "named", nargs="?", metavar="commit", help="the commit, or an acceptance such as A-1"
    )
    settled.add_argument("--from", dest="start", help="the first commit of a run")
    settled.add_argument(
        "--report", action="store_true", help="propose a period in which the gate reports"
    )
    settled.add_argument("--until", help="the last day of the report period")
    settled.add_argument("--through", help="the last commit of a run")
    settled.add_argument("--by", help="who proposes, decides, or withdraws")
    settled.add_argument("--reason", help="the justification, or the reason for a disposition")
    settled.add_argument("--classification", help="minor or major")
    settled.add_argument("--cause", help="the condition that led to the departure")
    settled.add_argument("--action", help="the corrective action that keeps it from recurring")
    settled.add_argument("--owner", help="who owns the corrective action")
    settled.add_argument("--due", help="the day the corrective action is due")
    settled.add_argument("--description", help="the departure and its effect")
    settled.add_argument("--limitations", help="what the acceptance limits")
    settled.add_argument("--closure", help="how and when the acceptance closes")
    deciding = settled.add_mutually_exclusive_group()
    for decision, text in (
        ("approve", "approve the acceptance"),
        ("defer", "defer the decision"),
        ("disapprove", "disapprove the acceptance"),
        ("close", "close the acceptance once its corrective action is done"),
        ("reschedule", "set a new due day for the corrective action, with --due"),
        ("withdraw", "withdraw the acceptance, keeping its record"),
    ):
        deciding.add_argument(
            f"--{decision}", dest="decision", action="store_const", const=decision, help=text
        )
    settled.add_argument("--dry-run", action="store_true", help="check, write nothing")
    listed = governance_verbs.add_parser(
        "settled", help="list the accepted commits on a repository's integration branch"
    )
    measured = governance_verbs.add_parser(
        "measures", help="print a release's governance measures, or their trend"
    )
    measured.add_argument("tag", nargs="?", help="the release's tag")
    measured.add_argument(
        "--trend", action="store_true", help="each release's flagged commits and findings"
    )
    closing = governance_verbs.add_parser(
        "close", help="close an audited release as the team's internal baseline"
    )
    closing.add_argument("tag", help="the release's tag")
    closing.add_argument("--by", help="who decides the close")
    closing.add_argument("--reason", help="why")
    closing.add_argument(
        "--classification",
        help="minor or major, for the acceptance the close makes of the accepted findings",
    )
    closing.add_argument("--withdraw", action="store_true", help="withdraw the close, keeping it")
    closing.add_argument("--dry-run", action="store_true", help="check, write nothing")
    written = governance_verbs.add_parser(
        "decisions",
        help="write the decisions of a repository's integration branch to the file a build reads",
    )
    written.add_argument(
        "--replace",
        action="store_true",
        help="write over the clone's file where it has a decision withdrawn in this workspace",
    )
    for chosen in (ruled, settled, listed, written, closing, measured):
        chosen.add_argument(
            "--repository", help="a repository a code section names; default the code section's"
        )
    signed = governance_verbs.add_parser("approvals", help="list the approvals the record has")
    signed.add_argument(
        "--kind", choices=governance_approvals.KINDS, help="list the approvals of this kind"
    )
    for verb, text, extra in (
        ("media", "record a release's media", "the folder with the media's files"),
        ("verify", "compare a copy of the media with the record", "the folder with the copy"),
        ("scans", "load a release's scan results", "the scans sheet, or a scanner's SARIF file"),
    ):
        shipped = release_verbs.add_parser(verb, help=text)
        shipped.add_argument("tag", help="the release's tag")
        shipped.add_argument("path", help=extra, nargs="+" if verb == "scans" else None)
        if verb != "verify":
            shipped.add_argument("--dry-run", action="store_true", help="print, write nothing")
        if verb == "scans":
            shipped.add_argument("--scanned-on", help="the day of the scan, for a SARIF file")
    excepted = release_verbs.add_parser("exception", help="record a scan exception")
    excepted.add_argument("tag", help="the release's tag")
    excepted.add_argument("--by", required=True, help="who granted the exception")
    excepted.add_argument("--reference", required=True, help="where the exception is written down")
    excepted.add_argument("--dry-run", action="store_true", help="check, write nothing")
    confirmed = release_verbs.add_parser("confirm", help="confirm the release's baseline")
    confirmed.add_argument("tag", help="the release's tag")
    confirmed.add_argument("--by", required=True, help="who confirms it")
    confirmed.add_argument("--reason", required=True, help="the reason, in a few words")
    confirmed.add_argument("--dry-run", action="store_true", help="check, write nothing")
    valued = release_verbs.add_parser("values", help="load the CMDB's release values sheet")
    valued.add_argument("path", help="the release values sheet, release-values.csv")
    valued.add_argument("--dry-run", action="store_true", help="check, write nothing")
    billed = release_verbs.add_parser("sbom", help="record a release's bill of materials")
    billed.add_argument("tag", help="the release's tag")
    billed.add_argument("path", nargs="?", help="the SPDX file; default the release build's")
    billed.add_argument("--dry-run", action="store_true", help="print, write nothing")
    billed.add_argument("--compare", metavar="EARLIER_TAG", help="list the packages that changed")
    billed.add_argument("--check", action="store_true", help="compare the packages with the CMDB")
    billed.add_argument("--media", action="store_true", help="compare the files with the media")
    described = release_verbs.add_parser("svd", help="write the release's SVD")
    described.add_argument("tag", help="the release's tag")
    declared = release_verbs.add_parser("problems", help="declare the problems it ships with")
    declared.add_argument("tag", help="the release's tag")
    declared.add_argument("--area", help="the area path of the release's product")
    declared.add_argument(
        "--again", action="store_true", help="declare anew, keeping the earlier declaration"
    )
    declared.add_argument("--by", help="who declares again")
    declared.add_argument("--reason", help="why the problems are declared again")
    declared.add_argument("--dry-run", action="store_true", help="check, write nothing")
    promoted = release_verbs.add_parser("promote", help="record the promotion decision")
    promoted.add_argument("tag", help="the release's tag")
    promoted.add_argument("--by", required=True, help="who decided")
    promoted.add_argument("--decision", required=True, help="the decision, in a few words")
    promoted.add_argument("--dry-run", action="store_true", help="check, write nothing")
    stated = release_verbs.add_parser("status", help="print a release's scans, media, promotion")
    stated.add_argument("tag", help="the release's tag")
    read_design = release_verbs.add_parser("design", help="read and keep a database's design")
    read_design.add_argument("tag", help="the release's tag")
    read_design.add_argument("--database", required=True, help="the designs section's name")
    read_design.add_argument(
        "--side", required=True, choices=("designed", "delivered"), help="which database to read"
    )
    read_design.add_argument("--dry-run", action="store_true", help="read, keep nothing")
    checked_design = release_verbs.add_parser(
        "design-check", help="compare the design and delivered databases"
    )
    checked_design.add_argument("tag", help="the release's tag")
    checked_design.add_argument("--database", required=True, help="the designs section's name")
    audited_design = release_verbs.add_parser(
        "design-audit", help="audit a release's database design against its scripts"
    )
    audited_design.add_argument("tag", help="the release's tag")
    audited_design.add_argument("--database", required=True, help="the designs section's name")
    audited_design.add_argument("--since", help="the earlier release's tag")
    status = nouns.add_parser("status", help="the status reports, read from the store")
    status_verbs = status.add_subparsers(dest="verb", metavar="<verb>", required=True)
    changes_parser = status_verbs.add_parser("changes", help="report each change's status")
    changes_parser.add_argument("--type", help="list the changes of this work item type")
    changes_parser.add_argument("--state", help="list the changes in this state")
    approved_parser = status_verbs.add_parser("approved", help="list the approved changes")
    approved_parser.add_argument("--iteration", help="list those under this iteration path")
    planned_parser = status_verbs.add_parser(
        "planned", help="list the changes planned for an iteration"
    )
    planned_parser.add_argument("--iteration", required=True, help="the iteration path")
    status_verbs.add_parser("design-documents", help="list the Features with no design document")
    lines_parser = status_verbs.add_parser("lines", help="count the lines of code changed")
    lines_parser.add_argument("--release", help="the release's tag")
    lines_parser.add_argument("--period", help="the first and last day, YYYY-MM-DD:YYYY-MM-DD")
    lines_parser.add_argument("--repository", help="a repository the settings file lists")
    metrics_parser = status_verbs.add_parser("metrics", help="count the work metrics")
    metrics_parser.add_argument("--iteration", help="the iteration path")
    metrics_parser.add_argument("--period", help="the first and last day, YYYY-MM-DD:YYYY-MM-DD")
    metrics_parser.add_argument("--area", help="the area path, which names a team")
    engineered = status_verbs.add_parser("engineering", help="count the engineering metrics")
    engineered.add_argument("--iteration", help="the iteration path")
    engineered.add_argument("--period", help="the first and last day, YYYY-MM-DD:YYYY-MM-DD")
    engineered.add_argument("--repository", help="one repository the settings file names")
    delivered = status_verbs.add_parser("delivery", help="count the release and delivery metrics")
    delivered.add_argument("--iteration", help="the iteration path")
    delivered.add_argument("--period", help="the first and last day, YYYY-MM-DD:YYYY-MM-DD")
    assured = status_verbs.add_parser("release-quality", help="count the release quality metrics")
    assured.add_argument("--iteration", help="the iteration path")
    assured.add_argument("--period", help="the first and last day, YYYY-MM-DD:YYYY-MM-DD")
    committed = status_verbs.add_parser(
        "commitment", help="list the Features a program increment committed to"
    )
    committed.add_argument("--pi", required=True, help="the program increment's name")
    committed.add_argument("--area", help="the area path, which names a team")
    predicted = status_verbs.add_parser(
        "predictability", help="count each team's PI predictability"
    )
    predicted.add_argument("--pi", required=True, help="the program increment's name")
    predicted.add_argument("--area", help="the area path, which names a team")
    listed_problems = status_verbs.add_parser("problems", help="list the problems")
    listed_problems.add_argument("--area", help="the area path, which names a team")
    causes = status_verbs.add_parser("pareto", help="count the problems by cause")
    causes.add_argument("--release", help="count the problems found in this release")
    causes.add_argument("--area", help="the area path, which names a team")
    screened = status_verbs.add_parser("screening", help="screen the open problems")
    screened.add_argument(
        "--since", help="count the shared causes of problems found since this day"
    )
    screened.add_argument("--area", help="the area path, which names a team")
    reviewed = status_verbs.add_parser("reviews", help="report the completed pull requests' votes")
    reviewed.add_argument("--repository", help="a repository the settings file lists")
    evidenced = status_verbs.add_parser("evidence", help="assemble a deliverable's evidence")
    evidenced.add_argument("deliverable", help="the deliverable's identifier")
    evidenced.add_argument(
        "--contract", help="the contract the deliverable is on, or all; default the settings file's"
    )
    evidenced.add_argument(
        "--order", help="the delivery order, where the number is on two orders of the contract"
    )
    for verb, text in (
        ("unimplemented", "list the requirements with no code in a release"),
        ("test-trace", "list a release's requirements with their tests"),
        ("requirements-trace", "trace a release's changes to their requirements"),
        ("matrix", "write the traceability matrix of a release"),
        ("requirement-changes", "list a release's requirement changes and their change requests"),
    ):
        traced = status_verbs.add_parser(verb, help=text)
        traced.add_argument("tag", help="the release's tag")
    parented = status_verbs.add_parser("parents", help="list each requirement's parent paragraph")
    parented.add_argument("tag", nargs="?", default="", help="the release's tag")
    for chosen in (audited, parented):
        chosen.add_argument(
            "--repository", help="a repository a code section names; default the code section's"
        )
    project = nouns.add_parser("project", help="the project's process on the server")
    project_verbs = project.add_subparsers(dest="verb", metavar="<verb>", required=True)
    set_up = project_verbs.add_parser("setup", help="add what the process lacks")
    set_up.add_argument("--write", action="store_true", help="add the absent items")
    warehouse = nouns.add_parser("warehouse", help="the warehouse's tables, dimensions, and facts")
    warehouse_verbs = warehouse.add_subparsers(dest="verb", metavar="<verb>", required=True)
    tabled = warehouse_verbs.add_parser("tables", help="plan, script, check, or apply the tables")
    actions = tabled.add_subparsers(dest="action", metavar="<action>", required=True)
    actions.add_parser("plan", help="print the tables the warehouse needs")
    scripted = actions.add_parser("script", help="write the script the warehouse database lacks")
    scripted.add_argument(
        "--empty", action="store_true", help="for an empty warehouse database, left unread"
    )
    actions.add_parser("check", help="report what the warehouse lacks or states otherwise")
    applied = actions.add_parser("apply", help="create what the warehouse lacks")
    applied.add_argument("--dry-run", action="store_true", help="print the script, run none")
    emptied = actions.add_parser("drop", help="drop the warehouse's tables, to build them again")
    emptied.add_argument(
        "--confirm", required=True, help="the warehouse database's name, typed back"
    )
    emptied.add_argument("--dry-run", action="store_true", help="print the script, run none")
    dimensioned = warehouse_verbs.add_parser(
        "dimensions", help="bring the dimensions to the CM tables"
    )
    dimensioned.add_argument("--dry-run", action="store_true", help="print the changes, make none")
    facted = warehouse_verbs.add_parser("facts", help="load the facts from the record export")
    facted.add_argument("--from", dest="source", required=True, help="the export's folder")
    facted.add_argument("--dry-run", action="store_true", help="print the changes, make none")
    warehouse_verbs.add_parser("control", help="print each loader's last run in the warehouse")
    placed = warehouse_verbs.add_parser(
        "settings", help="add the warehouse section to the settings file"
    )
    placed.add_argument("--server", required=True, help="the SQL Server's name or address")
    placed.add_argument("--cm-database", required=True, help="the database of the CM tables")
    placed.add_argument("--port", type=int, help="the SQL Server's port, 1433 when left out")
    placed.add_argument("--authentication", choices=("sql", "windows"), help="the way to sign in")
    placed.add_argument("--user", help="the SQL login, for a sql sign-in")
    placed.add_argument("--password-variable", help="the variable that holds the password")
    placed.add_argument("--database", help="the warehouse database, the CM database when left out")
    placed.add_argument("--schema", help="the warehouse's schema, wh when left out")
    placed.add_argument(
        "--certificate", help="the file of the authority's certificate that signed the server's"
    )
    _add_packages(parser, nouns)
    return parser


def _add_packages(parser: argparse.ArgumentParser, nouns: Any) -> None:
    """Add each installed package's module, and list its verbs with the kit's own commands."""
    extensions.OWN_MODULES.clear()
    extensions.OWN_MODULES.update(nouns.choices)
    added: list[tuple[str, str]] = []
    for module in extensions.load():
        noun = nouns.add_parser(
            module.name, help=f"{module.help} ({module.package} {module.version})"
        )
        verbs = noun.add_subparsers(dest="verb", metavar="<verb>", required=True)
        handlers = module.found.add_verbs(verbs)
        helps = {action.dest: action.help or "" for action in verbs._choices_actions}
        for verb, handler in handlers.items():
            VERBS[(module.name, verb)] = handler
            added.append((f"{module.name} {verb}", helps.get(verb, "")))
    if added:
        listed = COMMANDS + added
        width = max(len(name) for name, _ in listed)
        parser.epilog = "\n".join(
            ["commands:"] + [f"  cm {name.ljust(width)}  {help_line}" for name, help_line in listed]
        )


SettingsClient = Client
_WARNED: list[str] = []


def joined_settings(folder: Path, repository: str | None) -> settings.Settings:
    """Return the folder's settings, read through the server where it has the app's file."""
    try:
        server = settings.app_server(folder)
        if server is None:
            found = settings.load(folder)
        else:
            collection, variable = server
            token = os.environ.get(variable)
            if not token:
                raise Failure(
                    f"Environment variable {variable} is not set. The kit reads each"
                    f" repository's {settings.REPOSITORY_FILE} from the server, so each command"
                    " needs a token with Code (Read)"
                )
            client = SettingsClient(collection, token)

            def read(project: str, name: str, branch: str) -> str | None:
                try:
                    return client.file_text(project, name, "/" + settings.REPOSITORY_FILE, branch)
                except Unreachable as error:
                    raise settings.ServerUnreached(str(error)) from error

            notes: list[str] = []
            found = settings.load_joined(folder, read, repository, notes)
            for note in notes:
                print(note, file=sys.stderr)
    except (settings.NoSettingsFile, settings.BadSettingsFile, settings.SettingMissing) as error:
        raise Failure(str(error)) from error
    warning = settings.layout_warning(found, os.environ)
    if warning and not _WARNED:
        _WARNED.append(warning)
        print(warning, file=sys.stderr)
    return found


def _settings(args: argparse.Namespace) -> settings.Settings:
    folder = settings.workspace_folder(args.workspace)
    wanted = settings.chosen(getattr(args, "repository", None), os.environ)
    found = joined_settings(folder, wanted)
    project = getattr(args, "scope_project", None)
    if not project:
        return found
    names = found.repositories_in(project)
    if wanted and settings.folded(wanted) not in {settings.folded(n) for n in names}:
        raise Failure(f"Repository {wanted} is not in the project {project}")
    if names and found.layout == "joined" and found.project != project:
        found = joined_settings(folder, names[0])
    narrowed = found.within(project)
    store.scope(store.Scope(project, tuple(names)))
    return narrowed


def _settings_on(args: argparse.Namespace) -> settings.Settings:
    """Return the settings with the repository --repository names in the code section's place."""
    try:
        return _settings(args).as_code(args.repository)
    except settings.SettingMissing as error:
        raise Failure(str(error)) from error


def _kit_manual_lines(clone: Path | None) -> dict[str, str]:
    """Return the manual lines start knows: the kit's environment, its folder, and the clone."""
    found: dict[str, str] = {}
    if sys.prefix != sys.base_prefix:
        found["kit-env"] = sys.prefix
    kit = Path(__file__).resolve().parent.parent
    if any((kit / folder / "Manual.md").is_file() for folder in ("docs", "core/docs")):
        found["kit-repository"] = str(kit)
        found["docs-folder"] = str(kit / "docs")
    if clone is not None:
        found["clone-folder"] = str(clone.resolve())
    return found


def _record_start(args: argparse.Namespace) -> tuple[int, str]:
    folder = settings.workspace_folder(args.workspace)
    paths = [Path(one) for one in args.clone]
    clone = paths[0] if paths else None
    try:
        named_form = len(args.repository) > 1 or any("=" in r for r in args.repository)
        if named_form and args.integration_branch:
            raise start.Refused(
                "--integration-branch goes with one --repository <name>; give"
                " <name>=<integration-branch> for each repository in its place"
            )
        named = start.named(args.repository) if named_form else []
        found = [start.from_clone(path) for path in paths]
        cloned = {settings.folded(f["repository"][0]) for f in found}
        branches = {n: b for n, b, _ in named if settings.folded(n) in cloned}
        named = [r for r in named if settings.folded(r[0]) not in cloned]
        given = {line: getattr(args, line) for line in start.OPTIONS if line != "repository"}
        given["repository"] = None if named_form else (args.repository or [None])[0]
        if named and not paths:
            given["repository"], given["integration_branch"] = named[0][0], named[0][1]
        from_clone = dict(found[0]) if found else {}
        named_first = settings.folded(found[0]["repository"][0]) if found else ""
        first_branch = next(
            (b for n, b in branches.items() if settings.folded(n) == named_first), None
        )
        if first_branch:
            from_clone["integration_branch"] = (first_branch, start.GIVEN)
        repositories = start.clones(found, paths, branches) if len(paths) > 1 else []
        new = not workspace_module.settings_file(folder).exists()
        chosen, sources = start.chosen_values(
            given, from_clone, start.defaults(folder) if new else {}
        )
        if clone is not None and "integration_branch" not in chosen:
            raise start.Refused(start.no_default(clone, found[0]["repository"][0]))
        start.values({line: chosen.get(line) for line in start.OPTIONS})
        manual = _kit_manual_lines(clone) if new else {}
        if repositories:
            first = (chosen["repository"], chosen["integration_branch"], repositories[0][2])
            repositories = [first, *repositories[1:]]
        elif clone is not None:
            repositories = [
                (chosen["repository"], chosen["integration_branch"], str(clone.resolve()))
            ]
        repositories = [*repositories, *(named if paths else named[1:])]
        if named and not paths:
            repositories = [named[0], *repositories]
        start.once(repositories)
        planned = start.plan(folder, chosen, args.dry_run, sources, manual, repositories)
        if planned.differences:
            raise Failure(start.refusal(planned))
        created = None if args.dry_run or planned.already else start.make(folder, planned)
    except start.Refused as error:
        raise Failure(str(error)) from error
    return 0, start.text(planned, created, args.json)


def _record_resume(args: argparse.Namespace) -> tuple[int, str]:
    folder = settings.workspace_folder(args.workspace)
    try:
        walked = walk.walk(folder, os.environ)
    except walk.Unreadable as error:
        raise Failure(str(error)) from error
    shown = walk.as_json(walked) if args.json else walk.text(walked)
    command = walk.argv(walked, args.workspace)
    if not args.run or not command:
        return walked.exit, shown
    print(f"Running: cm {' '.join(command)}", flush=True)
    return main(command), ""


def _after(step: walk.Step) -> dict[str, str]:
    return {"step": step.title, "page": step.place, "section": step.heading, "file": step.file}


def _record_restart(args: argparse.Namespace) -> tuple[int, str]:
    s = _settings(args)
    try:
        listed = restart.listing(s)
    except restart.Refused as error:
        raise Failure(str(error)) from error
    if listed.empty:
        return 0, f"Nothing to empty in {s.folder}"
    if args.dry_run:
        if args.json:
            return 0, restart.as_json(listed, False, None)
        return 0, f"{restart.text(listed)}\nDry run: nothing emptied"
    if not args.yes:
        if not sys.stdin.isatty():
            raise Failure("No terminal to ask; give --yes to empty without the question")
        print(restart.text(listed))
        if input(restart.QUESTION).strip() != "yes":
            return 1, "Nothing emptied"
    try:
        left = restart.empty(s)
    except restart.Refused as error:
        raise Failure(str(error)) from error
    upcoming = walk.walk(s.folder, os.environ).next
    after = _after(upcoming[0]) if upcoming else None
    code = 1 if left else 0
    if args.json:
        return code, restart.as_json(listed, True, after)
    lines = [f"Emptied {len(listed.rows)} record types and {s.output_folder}"]
    lines += [f"Could not remove {entry}; close the program that has it open" for entry in left]
    if after:
        lines += [f"Next: {after['step']}", f"Page: {after['page']}"]
    return code, "\n".join(lines)


def _owners(s: settings.Settings) -> dict[str, str]:
    """Return each integration branch one repository alone has, for the store's decisions."""
    return store.branch_owners(s.repositories())


def _record_create(args: argparse.Namespace) -> tuple[int, str]:
    s = _settings(args)
    folder = s.folder
    result = store.create(folder, _owners(s))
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


def _workspace_upgrade(args: argparse.Namespace) -> tuple[int, str]:
    folder = _settings(args).folder
    if args.kit:
        code = pin_module.upgrade_to(folder, args.kit, args.wheels, args.dry_run)
        if code is not None:
            return code, ""
    result = store.upgrade(folder, args.dry_run)
    return 0, store.upgrade_text(workspace_module.store(folder), result)


def _workspace_environment(args: argparse.Namespace) -> tuple[int, str]:
    return pin_module.environment(settings.workspace_folder(args.workspace), args.wheels)


def _workspace_wheels(args: argparse.Namespace) -> tuple[int, str]:
    folder = settings.workspace_folder(args.workspace)
    wheels = pin_module.wheels_folder(args.wheels, folder)
    _, named = settings.local_kit(folder)
    pins: dict[str, kitpin.Pin] = {}
    for name, place in [(folder.name, folder), *((n, Path(f)) for n, f in named.items())]:
        if not place.is_dir():
            raise Failure(
                f"No workspace folder {place}, which {workspace_module.LOCAL_FILE} names as"
                f" {name}; correct the line, so no wheel it pins is deleted"
            )
        found = pin_module.pin_of(place)
        if found is not None:
            pins[name] = found
    try:
        branch = str(settings.read_app(folder).get("settings", {}).get("branch", "main"))
    except (settings.NoSettingsFile, settings.BadSettingsFile, settings.SettingMissing):
        branch = "main"
    builds = wheel_cleanup.builds_pin(folder, branch)
    if builds is not None:
        pins["builds"] = builds
    others = [Path(f) for f in args.folder]
    for other in others:
        if not other.is_dir():
            raise Failure(f"No folder {other}")
    plans = [wheel_cleanup.plan(wheels, wheel_cleanup.pinned(pins))]
    plans += [wheel_cleanup.plan(other, {}) for other in others]
    if args.delete:
        for each in plans:
            wheel_cleanup.delete(each)
    return 0, wheel_cleanup.text(plans, args.delete)


def _record_join(args: argparse.Namespace) -> tuple[int, str]:
    s = _settings(args)
    store.create(s.folder, _owners(s))
    at = governance_command.now()
    result = record_join.join(
        s.folder, Path(args.earlier), at, args.dry_run, output_folder=s.output_folder
    )
    return 0, record_join.text(result, args.dry_run, s.folder)


def _forward(folder: Path, s: settings.Settings) -> None:
    """Add the tables and columns the store lacks; a store waiting for the upgrade still reads."""
    store.create(folder, _owners(s))


def _record_status(args: argparse.Namespace) -> tuple[int, str]:
    s = _settings(args)
    folder = s.folder
    try:
        if workspace_module.store(folder).is_file():
            _forward(folder, s)
        counts = store.status(folder)
    except (store.NoStore, store.NotAStore, store.StoreBusy) as error:
        raise Failure(str(error)) from error
    if args.json:
        return 0, json.dumps(counts, indent=2)
    rows = [{"Record type": name, "Rows": count} for name, count in counts.items()]
    return 0, table.render(rows)


RECORDS = "records"


def _record_export(args: argparse.Namespace) -> tuple[int, str]:
    s = _settings(args)
    out = s.output_folder / RECORDS
    try:
        if workspace_module.store(s.folder).is_file():
            _forward(s.folder, s)
        written = record_export.write(s.folder, out, args.type, s.name, s.network)
    except (store.NoStore, store.NotAStore, store.StoreBusy, record_export.Refused) as error:
        raise Failure(str(error)) from error
    manifest = out / record_export.MANIFEST
    if args.json:
        return 0, manifest.read_text(encoding="utf-8").rstrip()
    rows = [{"Record type": w.type, "File": w.file, "Rows": w.rows} for w in written]
    return 0, f"{table.render(rows)}\nWrote {manifest}"


def _record_types(args: argparse.Namespace) -> tuple[int, str]:
    if args.markdown:
        return 0, types.markdown()
    if args.json:
        return 0, types.as_json()
    rows = [
        {"Record type": t.name, "Field": f.name, "Type": f.type, "Description": f.description}
        for t in types.RECORD_TYPES
        for f in t.fields
    ]
    return 0, table.render(rows)


def _record_find(args: argparse.Namespace) -> tuple[int, str]:
    s = _settings(args)
    checksum = record_find.checksum_of(args.value)
    if checksum is None:
        raise Failure(f"{args.value} is neither a file nor a SHA-256 checksum")
    try:
        found = record_find.matches(s, s.folder, checksum)
    except (store.NoStore, store.NotAStore, store.StoreBusy) as error:
        raise Failure(str(error)) from error
    code = 0 if found else 1
    if args.json:
        listed = [{"kind": m.kind, "record": m.record} for m in found]
        return code, json.dumps({"checksum": checksum, "matches": listed}, indent=2)
    if not found:
        return code, f"{checksum} matches no record"
    return code, "\n".join(record_find.text(m) for m in found)


def _record_fields(args: argparse.Namespace) -> tuple[int, str]:
    return record_fields.command(_settings(args), args.type, args.json)


def _record_model(args: argparse.Namespace) -> tuple[int, str]:
    return 0, "\n".join(str(path) for path in model.export(_settings(args)))


def _record_manual(args: argparse.Namespace) -> tuple[int, str]:
    folder = settings.workspace_folder(args.workspace)
    started = workspace_module.settings_file(folder).is_file()
    found = _settings(args) if started else settings.unstarted(folder, _kit_manual_lines(None))
    try:
        report = manual.build(found, Path(args.docs), [Path(p) for p in args.others])
    except manual.Refused as error:
        raise Failure(str(error)) from error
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
    return (1 if report.flagged() else 0), manual.text(report)


def _record_load(args: argparse.Namespace) -> tuple[int, str]:
    if args.reload and args.loader != "work-items":
        raise Failure("--reload is for the work-items loader")
    if args.sheet and args.loader != "objectives":
        raise Failure("A sheet is for the objectives loader")
    if args.repository and args.loader != "files":
        raise Failure("--repository is for the files load; the other loads read each repository")
    if args.loader == "objectives":
        return load_objectives.command(_settings(args), args.sheet, args.dry_run, args.json)
    if args.loader == "code":
        return load_code.command(_settings(args), args.dry_run, args.json)
    if args.loader == "files":
        return load_files.command(_settings_on(args), args.dry_run, args.json)
    if args.loader == "tags":
        return load_tags.command(_settings(args), args.dry_run, args.json)
    if args.loader == "people":
        return load_people.command(_settings(args), args.dry_run, args.json)
    return _per_project(
        args, lambda found: load_work_items.command(found, args.dry_run, args.json, args.reload)
    )


def each_project(s: settings.Settings) -> list[tuple[str, settings.Settings]]:
    """Return each project with its settings: its first repository's, with its repositories."""
    projects = s.projects()
    if len(projects) < 2:
        return [(projects[0] if projects else "", s)]
    return [(p, joined_settings(s.folder, s.repositories_in(p)[0]).within(p)) for p in projects]


def _per_project(
    args: argparse.Namespace, run: Callable[[settings.Settings], tuple[int, str]]
) -> tuple[int, str]:
    """Run a command once for each project with its own settings; exit with the highest code."""
    runs = [(project, run(found)) for project, found in each_project(_settings(args))]
    if len(runs) == 1:
        return runs[0][1]
    code = max(c for _, (c, _) in runs)
    if args.json:
        body = [{"project": p, "result": json.loads(t)} for p, (_, t) in runs]
        return code, json.dumps(body, indent=2)
    return code, "\n\n".join(f"Project {p}\n{t}" for p, (_, t) in runs)


def _change_list(args: argparse.Namespace) -> tuple[int, str]:
    s = _settings(args)
    if not args.repository and len(s.repositories()) > 1:
        return _change_list_each(s, args.json)
    try:
        rows = change_listing.rows(s, s.folder, args.repository)
    except (
        change_listing.NoCommits,
        change_listing.NoWorkItems,
        change_listing.UnknownRepository,
        store.NoStore,
    ) as error:
        raise Failure(str(error)) from error
    code = 1 if change_listing.flagged(rows) else 0
    line = change_listing.line_of(s.as_code(args.repository))
    with store.connect(s.folder) as db:
        governance_measures.note(db, line, rows, governance_command.now())
    if args.json:
        return code, json.dumps(change_listing.beside(s, s.folder, rows, args.repository), indent=2)
    return code, table.render(rows, limits={"Title": 32})


def _change_list_each(s: settings.Settings, as_json: bool) -> tuple[int, str]:
    """List each repository's integration branch, and exit 1 where any has a flagged commit."""
    try:
        listed = change_listing.each(s, s.folder)
    except (change_listing.NoWorkItems, store.NoStore) as error:
        raise Failure(str(error)) from error
    code = 1 if any(change_listing.flagged(rows) for _, _, rows in listed) else 0
    with store.connect(s.folder) as db:
        for name, branch, rows in listed:
            line = change_listing.Line(name, branch)
            governance_measures.note(db, line, rows, governance_command.now())
    if as_json:
        body = [
            {"Repository": name, "Branch": branch, **row}
            for name, branch, rows in listed
            for row in (change_listing.beside(s, s.folder, rows, name) if rows else [])
        ]
        return code, json.dumps(body, indent=2)
    shown = [
        f"{name} ({branch})\n"
        + (table.render(rows, limits={"Title": 32}) if rows else f"No commits on {branch}")
        for name, branch, rows in listed
    ]
    return code, "\n\n".join(shown)


def _change_show(args: argparse.Namespace) -> tuple[int, str]:
    s = _settings(args)
    try:
        result = show.change(s, s.folder, args.id)
    except show.NotAChange as error:
        return 1, str(error)
    except (show.NotInStore, store.NoStore) as error:
        raise Failure(str(error)) from error
    if args.json:
        return 0, json.dumps(
            {
                "id": result.id,
                "type": result.kind,
                "title": result.title,
                "state": result.state,
                "pull_requests": [vars(p) for p in result.pull_requests],
                "files": [vars(f) for f in result.files],
                "unread": result.unread,
            },
            indent=2,
        )
    return 0, show.text(result)


def _intake_convert(args: argparse.Namespace) -> tuple[int, str]:
    s = _settings(args)
    try:
        report = convert.run(s, Path(args.export), s.folder, args.dry_run, args.repository)
    except (
        export.NoExport,
        settings.SettingMissing,
        store.NoStore,
        store.NotAStore,
        store.StoreBusy,
    ) as error:
        raise Failure(str(error)) from error
    code = 1 if report.flagged() else 0
    return code, convert.as_json(report) if args.json else convert.text(report)


def _intake_create(args: argparse.Namespace) -> tuple[int, str]:
    s = _settings_on(args)
    try:
        collection, _ = s.require_work_tracking()
    except settings.SettingMissing as error:
        raise Failure(str(error)) from error
    token = os.environ.get(s.token_variable)
    if not token:
        raise Failure(f"Environment variable {s.token_variable} is not set")
    client = create.Client(collection, token)
    try:
        report = create.run(s, client, s.folder, args.dry_run)
    except (
        create.NoBranch,
        create.NoNumberField,
        create.WrongField,
        NoWorkItemType,
        settings.SettingMissing,
        CredentialRefused,
        Unreachable,
        ServerError,
        store.NoStore,
        store.NotAStore,
        store.StoreBusy,
    ) as error:
        raise Failure(str(error)) from error
    code = 2 if report.refused() else 1 if report.skipped() else 0
    return code, create.as_json(report) if args.json else create.text(report)


def _intake_list(args: argparse.Namespace) -> tuple[int, str]:
    s = _settings(args)
    try:
        rows = listing.rows(s, s.folder)
    except (store.NoStore, store.NotAStore) as error:
        raise Failure(str(error)) from error
    return 0, table.render(rows, as_json=args.json)


def _pipeline_gate(args: argparse.Namespace) -> tuple[int, str]:
    return gate.command(
        _settings(args), args.commit, not args.no_load, args.json, args.repository, args.stop
    )


def _pipeline_link(args: argparse.Namespace) -> tuple[int, str]:
    return link.command(
        _settings(args), args.pull_request, args.dry_run, args.json, args.repository
    )


def _pipeline_decisions(args: argparse.Namespace) -> tuple[int, str]:
    found = _settings(args)
    server = settings.app_server(found.folder)
    if server is None:
        raise Failure(
            "cm pipeline decisions reads the integration branch through the server, so the"
            " workspace needs the app's settings file"
        )
    collection, variable = server
    client = SettingsClient(collection, os.environ.get(variable, ""))
    return 0, settle.take(found, found.folder, client.file_text)


def _project_setup(args: argparse.Namespace) -> tuple[int, str]:
    return project_setup.command(_settings(args), args.write, args.json)


def _pipeline_create(args: argparse.Namespace) -> tuple[int, str]:
    return pipeline_create.command(
        _settings(args), args.branch, args.write, args.json, args.file, args.repository, args.name
    )


def _pipeline_policies(args: argparse.Namespace) -> tuple[int, str]:
    return _per_project(args, lambda found: pipeline_policies.command(found, args.json, args.write))


def _pipeline_audit(args: argparse.Namespace) -> tuple[int, str]:
    s = _settings_on(args)
    return status_command.run(
        s,
        "audit",
        pipeline_audit.columns(s),
        lambda: pipeline_audit.rows(s, s.folder),
        pipeline_audit.flagged,
        args.json,
        kind="pipeline",
    )


def _pipeline_collect(args: argparse.Namespace) -> tuple[int, str]:
    s = _settings(args)
    at = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    try:
        if workspace_module.store(s.folder).is_file():
            store.create(s.folder, _owners(s))
        report = pipeline_atc.collect(s, s.folder, at, args.dry_run, args.reload)
    except pipeline_atc.Refused as error:
        raise Failure(str(error)) from error
    code = 1 if report.flagged() else 0
    body = json.dumps(asdict(report), indent=2)
    note = ""
    if not args.dry_run:
        note = output.keep(s.output_folder, pipeline_atc.LOADER, report.started, body)
    return code, body if args.json else output.with_note(pipeline_atc.text(report), note)


def _pipeline_runs(args: argparse.Namespace) -> tuple[int, str]:
    s = _settings(args)
    try:
        if workspace_module.store(s.folder).is_file():
            store.create(s.folder, _owners(s))
        rows = pipeline_atc.rows(s, s.folder, args.verify)
    except pipeline_atc.Refused as error:
        raise Failure(str(error)) from error
    return (1 if pipeline_atc.flagged(rows) else 0), table.render(rows, as_json=args.json)


def _settings_check(args: argparse.Namespace) -> tuple[int, str]:
    folder = settings.workspace_folder(args.workspace)
    try:
        app = settings.read_app(folder)
        server = settings.app_server(folder)
    except (settings.NoSettingsFile, settings.BadSettingsFile, settings.SettingMissing) as error:
        raise Failure(str(error)) from error
    if server is None:
        raise Failure(f"{workspace_module.settings_file(folder)} is not the app's settings file")
    collection, variable = server
    token = os.environ.get(variable)
    if not token:
        raise Failure(f"Environment variable {variable} is not set")
    try:
        branch = str(app.get("settings", {}).get("branch", "main"))
        facts = settings_check.read_facts(
            app, SettingsClient(collection, token), f"refs/heads/{branch}"
        )
        found = settings_check.faults(app, facts, datetime.now(UTC).date().isoformat())
        kit_faults, workspaces = pin_module.check(folder)
        found += kit_faults
    except (CredentialRefused, Unreachable, ServerError, settings_check.BadListing) as error:
        raise Failure(str(error)) from error
    as_of = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    evidence = output.evidence_path(
        workspace_module.output(folder, settings.output_line(app)), "settings-check", as_of
    )
    evidence.write_text(settings_check.text(found, as_json=True))
    code = settings_check.exit_code(found)
    if args.json:
        return code, settings_check.text(found, as_json=True)
    shown = pin_module.listed_text(workspaces)
    return code, f"{settings_check.text(found)}\n\nWorkspaces:\n{shown}\nEvidence: {evidence}"


def _settings_show(args: argparse.Namespace) -> tuple[int, str]:
    found = _settings(args)
    try:
        return 0, settings_show.text(found, args.repository, args.json)
    except settings_show.NotListed as error:
        raise Failure(str(error)) from error


def _pipeline_template(args: argparse.Namespace) -> tuple[int, str]:
    items = _gated_items(args)
    found = _settings_or_none(args)
    joined = found is not None and found.layout == "joined"
    if args.compliance:
        return 0, template.compliance(found.atc_evidence_store if found is not None else "")
    return 0, template.render(
        args.agent,
        args.media,
        items,
        found.settings_repository if found is not None and joined else None,
        found.project if found is not None and joined else None,
        found.runs_atc(found.repository or "") if found is not None else True,
        found.settings_branch if found is not None else "main",
    )


def _settings_or_none(args: argparse.Namespace) -> settings.Settings | None:
    """Return the settings the repository --repository names, or None with no settings file."""
    folder = settings.workspace_folder(args.workspace)
    if not workspace_module.settings_file(folder).is_file():
        return None
    return _settings_on(args)


def _gated_items(args: argparse.Namespace) -> tuple[str, ...]:
    """Return the release and protected branch items of the repository's branching scheme.

    Outcomes: the items of the repository --repository names, else the default's, its
    integration branch aside; none where the workspace has no settings file or the file
    names no repository.
    """
    folder = settings.workspace_folder(args.workspace)
    if not workspace_module.settings_file(folder).is_file():
        return ()
    found = _settings_on(args)
    if not found.repository:
        return ()
    scheme = branching.of(found, found.repository)
    return tuple(item for item in scheme.protected if item != found.integration_branch)


def _pipeline_release_check(args: argparse.Namespace) -> tuple[int, str]:
    return release_check.command(_settings(args), args.tag, not args.no_load, args.json)


def _release_list(args: argparse.Namespace) -> tuple[int, str]:
    return release_command.releases(_settings(args), args.json)


def _release_contents(args: argparse.Namespace) -> tuple[int, str]:
    return release_command.installs(_settings(args), args.tag, args.since, args.json, args.files)


def _release_audit(args: argparse.Namespace) -> tuple[int, str]:
    return release_command.audits(_settings(args), args.tag, args.since, args.json, args.iteration)


def _install_expect(args: argparse.Namespace) -> tuple[int, str]:
    return install_command.expect(_settings(args), args.file, args.dry_run, args.json)


def _install_report(args: argparse.Namespace) -> tuple[int, str]:
    return install_command.installs(_settings(args), args.file, args.dry_run, args.json)


def _install_list(args: argparse.Namespace) -> tuple[int, str]:
    return install_command.listing(_settings(args), args.site, args.json)


def _install_compare(args: argparse.Namespace) -> tuple[int, str]:
    return install_command.comparison(_settings(args), args.all, args.json)


def _document_register(args: argparse.Namespace) -> tuple[int, str]:
    return document_command.registers(_settings(args), args.file, args.dry_run, args.json)


def _document_reviews(args: argparse.Namespace) -> tuple[int, str]:
    return document_command.reviewed(_settings(args), args.file, args.dry_run, args.json)


def _document_cdrls(args: argparse.Namespace) -> tuple[int, str]:
    return document_command.listed(_settings(args), args.file, args.dry_run, args.json)


def _document_submissions(args: argparse.Namespace) -> tuple[int, str]:
    return document_command.submitted(_settings(args), args.file, args.dry_run, args.json)


def _document_verify(args: argparse.Namespace) -> tuple[int, str]:
    return document_command.verifies(_settings(args), args.json)


def _document_list(args: argparse.Namespace) -> tuple[int, str]:
    return document_command.lists(_settings(args), args.latest, args.json)


def _document_bundle(args: argparse.Namespace) -> tuple[int, str]:
    return document_command.bundles(_settings(args), args.tag, args.repository, args.dry_run)


def _document_bundles(args: argparse.Namespace) -> tuple[int, str]:
    return document_command.bundled(_settings(args), args.json)


def _document_deliveries(args: argparse.Namespace) -> tuple[int, str]:
    return document_command.delivers(_settings(args), args.contract, args.json)


def _transfer_request(args: argparse.Namespace) -> tuple[int, str]:
    facts = {
        name: getattr(args, name)
        for name in ("direction", "requester", "reviewer", "media", "classification")
    }
    return transfer_command.requests(_settings(args), args.folder, facts, args.dry_run, args.json)


def _transfer_approve(args: argparse.Namespace) -> tuple[int, str]:
    return transfer_command.approves(_settings(args), args.reference, args.agent, args.dry_run)


def _transfer_receive(args: argparse.Namespace) -> tuple[int, str]:
    return transfer_command.receives(
        _settings(args), args.manifest, args.folder, args.dry_run, args.json, args.received_by
    )


def _transfer_receipt(args: argparse.Namespace) -> tuple[int, str]:
    facts = {
        "sender": args.sender,
        "received_by": args.received_by,
        "accepted_against": args.accepted_against,
        "checks": args.check,
        "exception": args.exception,
        "authorized_by": args.authorized_by,
    }
    return transfer_command.receipt(_settings(args), args.folder, facts, args.dry_run, args.json)


def _transfer_receipts(args: argparse.Namespace) -> tuple[int, str]:
    return transfer_command.received(_settings(args), args.reference, args.json)


def _transfer_list(args: argparse.Namespace) -> tuple[int, str]:
    return transfer_command.lists(_settings(args), args.json)


def _transfer_show(args: argparse.Namespace) -> tuple[int, str]:
    return transfer_command.shows(_settings(args), args.reference, args.json)


def _warehouse_tables(args: argparse.Namespace) -> tuple[int, str]:
    return warehouse_command.tables(
        _settings(args),
        args.action,
        getattr(args, "empty", False),
        getattr(args, "dry_run", False),
        os.environ,
        args.json,
        getattr(args, "confirm", None),
    )


def _warehouse_dimensions(args: argparse.Namespace) -> tuple[int, str]:
    return warehouse_command.dimensions(_settings(args), args.dry_run, os.environ, args.json)


def _warehouse_facts(args: argparse.Namespace) -> tuple[int, str]:
    return warehouse_command.load_facts(
        _settings(args), Path(args.source), args.dry_run, os.environ, args.json
    )


def _warehouse_control(args: argparse.Namespace) -> tuple[int, str]:
    return warehouse_command.control(_settings(args), os.environ, args.json)


def _warehouse_settings(args: argparse.Namespace) -> tuple[int, str]:
    return warehouse_command.write_settings(
        _settings(args),
        args.server,
        args.cm_database,
        args.port,
        args.authentication,
        args.user,
        args.password_variable,
        args.database,
        args.schema,
        args.certificate,
    )


def _excerpt_map(args: argparse.Namespace) -> tuple[int, str]:
    return excerpt_command.loads(_settings(args), "map", args.file, args.dry_run, args.json)


def _excerpt_interfaces(args: argparse.Namespace) -> tuple[int, str]:
    return excerpt_command.loads(_settings(args), "interfaces", args.file, args.dry_run, args.json)


def _excerpt_components(args: argparse.Namespace) -> tuple[int, str]:
    return excerpt_command.lists(_settings(args), args.id, args.json)


def _excerpt_mark(args: argparse.Namespace) -> tuple[int, str]:
    return excerpt_command.marks(
        _settings(args), args.id, args.component, args.reason, args.by, args.clear
    )


def _excerpt_check(args: argparse.Namespace) -> tuple[int, str]:
    return excerpt_command.checks(_settings(args), args.tag, args.since, args.json)


def _service_register(args: argparse.Namespace) -> tuple[int, str]:
    return service_command.registers(_settings(args), args.file, args.dry_run, args.json)


def _service_list(args: argparse.Namespace) -> tuple[int, str]:
    return service_command.lists(_settings(args), args.json)


def _service_support(args: argparse.Namespace) -> tuple[int, str]:
    return service_command.supports(_settings(args), args.days, args.json)


def _service_impact(args: argparse.Namespace) -> tuple[int, str]:
    return service_command.impacts(_settings(args), args.service, args.json)


def _service_requests(args: argparse.Namespace) -> tuple[int, str]:
    return service_command.asks(_settings(args), args.json)


def _governance_findings(args: argparse.Namespace) -> tuple[int, str]:
    return governance_command.lists(_settings(args), args.tag, args.since, args.json)


def _governance_assign(args: argparse.Namespace) -> tuple[int, str]:
    return governance_command.assigns(
        _settings(args), args.tag, args.since, args.commit, args.owner, args.due, args.dry_run
    )


def _governance_accept(args: argparse.Namespace) -> tuple[int, str]:
    return governance_command.accepts(
        _settings(args),
        args.tag,
        args.since,
        args.commit,
        args.by,
        args.reason,
        args.withdraw,
        args.dry_run,
    )


def _governance_control(args: argparse.Namespace) -> tuple[int, str]:
    recording = args.day is not None or args.commit is not None or args.tag is not None
    printing = not recording and not args.withdraw
    if printing and _each(args):
        return governance_command.each_repository(
            _settings(args),
            lambda s: governance_command.controls(
                s, None, args.by, args.reason, args.dry_run, args.json
            ),
            args.json,
        )
    return governance_command.controls(
        _settings_on(args),
        args.day,
        args.by,
        args.reason,
        args.dry_run,
        args.json,
        args.commit,
        args.tag,
        args.audit or "",
        args.plan or "",
        args.withdraw,
        args.repository,
    )


def _governance_settle(args: argparse.Namespace) -> tuple[int, str]:
    asked = governance_command.Settle(
        **{f.name: getattr(args, f.name) for f in fields(governance_command.Settle)}
    )
    return governance_command.settles(_settings_on(args), asked)


def _governance_settled(args: argparse.Namespace) -> tuple[int, str]:
    if _each(args):
        return governance_command.each_repository(
            _settings(args), lambda s: governance_command.settled(s, args.json), args.json
        )
    return governance_command.settled(_settings_on(args), args.json)


def _each(args: argparse.Namespace) -> bool:
    """Return whether a reading command reads each repository: no --repository, and several."""
    return not args.repository and len(_settings(args).repositories()) > 1


def _governance_measures(args: argparse.Namespace) -> tuple[int, str]:
    return governance_command.measured(_settings_on(args), args.tag, args.trend, args.json)


def _governance_close(args: argparse.Namespace) -> tuple[int, str]:
    return governance_command.closes(
        _settings(args),
        args.tag,
        args.by,
        args.reason,
        args.classification or "",
        args.withdraw,
        args.dry_run,
        args.repository,
    )


def _governance_decisions(args: argparse.Namespace) -> tuple[int, str]:
    s = _settings_on(args)
    return governance_command.decisions(
        s, (s.repository or "") if args.repository else "", args.replace
    )


def _governance_approvals(args: argparse.Namespace) -> tuple[int, str]:
    return governance_command.approved(_settings(args), args.kind, args.json)


def _release_media(args: argparse.Namespace) -> tuple[int, str]:
    return release_command.medias(_settings(args), args.tag, args.path, args.dry_run, args.json)


def _release_design(args: argparse.Namespace) -> tuple[int, str]:
    return release_command.designs(
        _settings(args), args.tag, args.database, args.side, args.dry_run, os.environ, args.json
    )


def _release_design_check(args: argparse.Namespace) -> tuple[int, str]:
    return release_command.design_checks(_settings(args), args.tag, args.database, args.json)


def _release_design_audit(args: argparse.Namespace) -> tuple[int, str]:
    return release_command.design_audits(
        _settings(args), args.tag, args.database, args.json, os.environ, args.since
    )


def _release_verify(args: argparse.Namespace) -> tuple[int, str]:
    return release_command.verifies(_settings(args), args.tag, args.path, args.json)


def _release_scans(args: argparse.Namespace) -> tuple[int, str]:
    return release_command.scanned(
        _settings(args), args.tag, args.path, args.dry_run, args.json, args.scanned_on
    )


def _release_exception(args: argparse.Namespace) -> tuple[int, str]:
    return release_command.decides(
        _settings(args), args.tag, "scan exception", args.by, args.reference, args.dry_run
    )


def _release_confirm(args: argparse.Namespace) -> tuple[int, str]:
    return release_command.confirms(_settings(args), args.tag, args.by, args.reason, args.dry_run)


def _release_values(args: argparse.Namespace) -> tuple[int, str]:
    return release_command.loads_values(_settings(args), args.path, args.dry_run, args.json)


def _release_sbom(args: argparse.Namespace) -> tuple[int, str]:
    return release_command.sboms(
        _settings(args),
        args.tag,
        args.path,
        args.dry_run,
        args.json,
        compare=args.compare,
        check=args.check,
        media=args.media,
    )


def _release_svd(args: argparse.Namespace) -> tuple[int, str]:
    return release_command.svds(_settings(args), args.tag, args.json)


def _release_problems(args: argparse.Namespace) -> tuple[int, str]:
    if args.again and not (args.by and args.reason):
        raise Failure("Give --by and --reason with --again: who declares again, and why")
    if not args.again and (args.by or args.reason):
        raise Failure("--by and --reason go with --again")
    again = release_baseline.Again(args.by, args.reason) if args.again else None
    return release_command.declares(
        _settings(args), args.tag, args.dry_run, args.json, args.area, again
    )


def _release_promote(args: argparse.Namespace) -> tuple[int, str]:
    return release_command.decides(
        _settings(args), args.tag, "promotion", args.by, args.decision, args.dry_run
    )


def _release_status(args: argparse.Namespace) -> tuple[int, str]:
    return release_command.statuses(_settings(args), args.tag, args.json)


def _unflagged(rows: list[dict[str, Any]]) -> bool:
    return False


def _status_changes(args: argparse.Namespace) -> tuple[int, str]:
    s = _settings(args)
    return status_command.run(
        s,
        "changes",
        status_changes.COLUMNS,
        lambda: status_changes.rows(s, s.folder, kind=args.type, state=args.state),
        _unflagged,
        args.json,
    )


def _status_approved(args: argparse.Namespace) -> tuple[int, str]:
    s = _settings(args)
    if args.iteration and workspace_module.store(s.folder).is_file():
        store.create(s.folder, _owners(s))
    return status_command.run(
        s,
        "approved",
        status_changes.APPROVED_COLUMNS,
        lambda: status_changes.approved(s, s.folder, args.iteration),
        _unflagged,
        args.json,
    )


def _status_planned(args: argparse.Namespace) -> tuple[int, str]:
    s = _settings(args)
    if workspace_module.store(s.folder).is_file():
        store.create(s.folder, _owners(s))
    return status_command.run(
        s,
        "planned",
        status_changes.PLANNED_COLUMNS,
        lambda: status_changes.planned(s, s.folder, args.iteration),
        lambda rows: not rows,
        args.json,
    )


def _status_design_documents(args: argparse.Namespace) -> tuple[int, str]:
    s = _settings(args)
    return status_command.run(
        s,
        "design-documents",
        status_design.COLUMNS,
        lambda: status_design.features(s, s.folder),
        bool,
        args.json,
    )


def _status_lines(args: argparse.Namespace) -> tuple[int, str]:
    return status_lines.command(_settings_on(args), args.release, args.period, args.json)


def _status_commitment(args: argparse.Namespace) -> tuple[int, str]:
    return status_commitment.command(_settings(args), args.pi, args.area, args.json, os.environ)


def _status_predictability(args: argparse.Namespace) -> tuple[int, str]:
    return status_predictability.command(_settings(args), args.pi, args.area, args.json, os.environ)


def _status_problems(args: argparse.Namespace) -> tuple[int, str]:
    return status_problems.problems_command(_settings(args), args.area, args.json, os.environ)


def _status_pareto(args: argparse.Namespace) -> tuple[int, str]:
    return status_problems.pareto_command(
        _settings(args), args.release, args.area, args.json, os.environ
    )


def _status_screening(args: argparse.Namespace) -> tuple[int, str]:
    return status_screening.command(_settings(args), args.since, args.area, args.json, os.environ)


def _status_metrics(args: argparse.Namespace) -> tuple[int, str]:
    return status_metrics.command(
        _settings(args), args.iteration, args.period, args.area, args.json, os.environ
    )


def _status_engineering(args: argparse.Namespace) -> tuple[int, str]:
    return status_engineering.command(
        _settings(args), args.iteration, args.period, args.repository, args.json, os.environ
    )


def _status_delivery(args: argparse.Namespace) -> tuple[int, str]:
    return status_delivery.command(
        _settings(args), args.iteration, args.period, args.json, os.environ
    )


def _status_release_quality(args: argparse.Namespace) -> tuple[int, str]:
    return status_quality.command(
        _settings(args), args.iteration, args.period, args.json, os.environ
    )


def _of(contract: str, order: str) -> str:
    return f" of {submissions.where(contract, order)}" if contract or order else ""


def _status_evidence(args: argparse.Namespace) -> tuple[int, str]:
    s = _settings(args)
    at = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    try:
        if workspace_module.store(s.folder).is_file():
            store.create(s.folder, _owners(s))
        contract = submissions.chosen(s.document_contract, args.contract)
        found = status_evidence.rows(s.folder, args.deliverable, contract, args.order)
    except (
        status_evidence.NoDeliverable,
        status_evidence.Ambiguous,
        status_moment.NoLoad,
        store.NoStore,
        store.NotAStore,
        store.StoreBusy,
    ) as error:
        raise Failure(str(error)) from error
    path = status_evidence.write(s, found, at)
    code = 1 if status_evidence.flagged(found.rows) else 0
    if args.json:
        body = {
            "deliverable": found.deliverable,
            "contract": found.contract,
            "delivery_order": found.delivery_order,
            "as_of": found.as_of,
            "complete": code == 0,
            "evidence": str(path),
            "rows": found.rows,
        }
        return code, json.dumps(body, indent=2)
    lines = [
        f"Deliverable {found.deliverable}{_of(found.contract, found.delivery_order)},"
        f" as of {found.as_of}",
        table.render(found.rows),
        f"Evidence: {path}",
    ]
    return code, "\n".join(lines)


def _status_reviews(args: argparse.Namespace) -> tuple[int, str]:
    s = _settings_on(args)
    return status_command.run(
        s,
        "reviews",
        status_reviews.COLUMNS,
        lambda: status_reviews.rows(s, s.folder),
        status_reviews.flagged,
        args.json,
    )


TRACES = {
    "unimplemented": traces.unimplemented,
    "test-trace": traces.test_trace,
    "requirements-trace": status_matrix.requirements_trace,
    "matrix": status_matrix.matrix,
    "requirement-changes": status_requirement_changes.changes,
}


def _status_trace(args: argparse.Namespace) -> tuple[int, str]:
    s = _settings(args)
    report = TRACES[args.verb]
    return trace_command.run(
        s, args.verb, args.tag, lambda: report(s, s.folder, args.tag), args.json
    )


def _status_parents(args: argparse.Namespace) -> tuple[int, str]:
    s = _settings_on(args)
    return trace_command.run(
        s, "parents", args.tag, lambda: status_parents.parents(s, s.folder, args.tag), args.json
    )


VERBS: dict[tuple[str, str], Callable[[argparse.Namespace], tuple[int, str]]] = {
    ("pipeline", "gate"): _pipeline_gate,
    ("pipeline", "release-check"): _pipeline_release_check,
    ("pipeline", "link"): _pipeline_link,
    ("pipeline", "decisions"): _pipeline_decisions,
    ("pipeline", "audit"): _pipeline_audit,
    ("pipeline", "policies"): _pipeline_policies,
    ("pipeline", "create"): _pipeline_create,
    ("project", "setup"): _project_setup,
    ("pipeline", "collect"): _pipeline_collect,
    ("pipeline", "runs"): _pipeline_runs,
    ("pipeline", "template"): _pipeline_template,
    ("settings", "show"): _settings_show,
    ("settings", "check"): _settings_check,
    ("release", "list"): _release_list,
    ("release", "contents"): _release_contents,
    ("release", "audit"): _release_audit,
    ("install", "expect"): _install_expect,
    ("install", "report"): _install_report,
    ("install", "list"): _install_list,
    ("install", "compare"): _install_compare,
    ("document", "register"): _document_register,
    ("document", "reviews"): _document_reviews,
    ("document", "cdrls"): _document_cdrls,
    ("document", "submissions"): _document_submissions,
    ("document", "verify"): _document_verify,
    ("document", "list"): _document_list,
    ("document", "deliveries"): _document_deliveries,
    ("document", "bundle"): _document_bundle,
    ("document", "bundles"): _document_bundles,
    ("warehouse", "tables"): _warehouse_tables,
    ("warehouse", "dimensions"): _warehouse_dimensions,
    ("warehouse", "facts"): _warehouse_facts,
    ("warehouse", "control"): _warehouse_control,
    ("warehouse", "settings"): _warehouse_settings,
    ("transfer", "request"): _transfer_request,
    ("transfer", "approve"): _transfer_approve,
    ("transfer", "receive"): _transfer_receive,
    ("transfer", "list"): _transfer_list,
    ("transfer", "receipt"): _transfer_receipt,
    ("transfer", "receipts"): _transfer_receipts,
    ("transfer", "show"): _transfer_show,
    ("excerpt", "map"): _excerpt_map,
    ("excerpt", "interfaces"): _excerpt_interfaces,
    ("excerpt", "components"): _excerpt_components,
    ("excerpt", "mark"): _excerpt_mark,
    ("excerpt", "check"): _excerpt_check,
    ("service", "register"): _service_register,
    ("service", "list"): _service_list,
    ("service", "support"): _service_support,
    ("service", "impact"): _service_impact,
    ("service", "requests"): _service_requests,
    ("governance", "findings"): _governance_findings,
    ("governance", "assign"): _governance_assign,
    ("governance", "accept"): _governance_accept,
    ("governance", "approvals"): _governance_approvals,
    ("governance", "control"): _governance_control,
    ("governance", "settle"): _governance_settle,
    ("governance", "settled"): _governance_settled,
    ("governance", "decisions"): _governance_decisions,
    ("governance", "close"): _governance_close,
    ("governance", "measures"): _governance_measures,
    ("release", "media"): _release_media,
    ("release", "verify"): _release_verify,
    ("release", "design"): _release_design,
    ("release", "design-check"): _release_design_check,
    ("release", "design-audit"): _release_design_audit,
    ("release", "scans"): _release_scans,
    ("release", "exception"): _release_exception,
    ("release", "confirm"): _release_confirm,
    ("release", "problems"): _release_problems,
    ("release", "values"): _release_values,
    ("release", "sbom"): _release_sbom,
    ("release", "svd"): _release_svd,
    ("release", "promote"): _release_promote,
    ("release", "status"): _release_status,
    ("status", "changes"): _status_changes,
    ("status", "approved"): _status_approved,
    ("status", "planned"): _status_planned,
    ("status", "design-documents"): _status_design_documents,
    ("status", "lines"): _status_lines,
    ("status", "metrics"): _status_metrics,
    ("status", "engineering"): _status_engineering,
    ("status", "delivery"): _status_delivery,
    ("status", "release-quality"): _status_release_quality,
    ("status", "commitment"): _status_commitment,
    ("status", "problems"): _status_problems,
    ("status", "predictability"): _status_predictability,
    ("status", "pareto"): _status_pareto,
    ("status", "screening"): _status_screening,
    ("status", "reviews"): _status_reviews,
    ("status", "evidence"): _status_evidence,
    ("status", "unimplemented"): _status_trace,
    ("status", "test-trace"): _status_trace,
    ("status", "requirements-trace"): _status_trace,
    ("status", "matrix"): _status_trace,
    ("status", "requirement-changes"): _status_trace,
    ("status", "parents"): _status_parents,
    ("intake", "convert"): _intake_convert,
    ("intake", "create"): _intake_create,
    ("intake", "list"): _intake_list,
    ("change", "list"): _change_list,
    ("change", "show"): _change_show,
    ("record", "start"): _record_start,
    ("record", "resume"): _record_resume,
    ("record", "restart"): _record_restart,
    ("record", "create"): _record_create,
    ("record", "status"): _record_status,
    ("record", "join"): _record_join,
    ("record", "types"): _record_types,
    ("record", "load"): _record_load,
    ("record", "find"): _record_find,
    ("record", "fields"): _record_fields,
    ("record", "model"): _record_model,
    ("record", "manual"): _record_manual,
    ("record", "export"): _record_export,
    ("workspace", "upgrade"): _workspace_upgrade,
    ("workspace", "environment"): _workspace_environment,
    ("workspace", "wheels"): _workspace_wheels,
}


def _surrogate(word: str) -> bool:
    """Return whether the word has a byte the terminal could not turn into text."""
    return any(0xD800 <= ord(c) <= 0xDFFF for c in word)


def _blank(argv: list[str]) -> str | None:
    """Return what was given a blank value, an option by its name or an argument, or None."""
    for at, word in enumerate(argv):
        name, equals, value = word.partition("=")
        if name.startswith("--") and equals and not value.strip():
            return name
        if not word.strip():
            before = argv[at - 1] if at else ""
            return before if before.startswith("--") and "=" not in before else "An argument"
    return None


LOCK_WAIT = 30.0


def _workspace_lock(args: argparse.Namespace) -> AbstractContextManager[object]:
    """Take the workspace lock shared while a command runs in a folder with a store.

    cm workspace upgrade takes the lock alone itself, so it starts when no command runs.
    """
    if (args.noun, args.verb) == ("workspace", "upgrade"):
        return nullcontext()
    folder = settings.workspace_folder(args.workspace)
    if not workspace_module.store(folder).is_file():
        return nullcontext()
    return WorkspaceLock(workspace_module.lock_file(folder), timeout=LOCK_WAIT, shared=True)


def main(argv: list[str] | None = None) -> int:
    """Run the kit and return its exit code."""
    typed = list(sys.argv[1:] if argv is None else argv)
    pinned = pin_module.dispatch(typed)
    if pinned is not None:
        return pinned
    parser = _parser()
    args = parser.parse_args(argv)
    if not args.noun or not args.verb:
        parser.print_help()
        print("cm needs a command, such as cm record status", file=sys.stderr)
        return 2
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")
    if any(not word.isprintable() or _surrogate(word) for word in typed):
        print("An argument is not text the kit can read", file=sys.stderr)
        return 2
    blank = _blank(typed)
    if blank:
        print(f"{blank} needs a value", file=sys.stderr)
        return 2
    try:
        with _workspace_lock(args):
            code, text = VERBS[(args.noun, args.verb)](args)
    except (
        Failure,
        store.NoStore,
        store.NotAStore,
        store.StoreBusy,
        store.ScopedWrite,
        store.UpgradeNeeded,
        store.PinFault,
        BadPin,
        FormatFault,
        LockTimeout,
        settings.SettingMissing,
        settings.BadSettingsFile,
    ) as error:
        print(error, file=sys.stderr)
        return 2
    except (sqlite3.Error, OSError) as error:
        print(f"Could not finish: {error}", file=sys.stderr)
        return 2
    finally:
        store.scope(None)
    if text:
        print(text)
    return code


if __name__ == "__main__":
    sys.exit(main())
