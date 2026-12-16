"""The create step: Features, branches, and links for change requests."""

import html
import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Protocol

from cmkit import settings as settings_module
from cmkit.ado import BranchRefused, Client, ServerError
from cmkit.database import records
from cmkit.errors import Failure
from cmkit.store import store

__all__ = [
    "Client",
    "Creator",
    "NoBranch",
    "NoNumberField",
    "Report",
    "Row",
    "WrongField",
    "run",
]


class NoBranch(Failure):
    """The integration branch is not in the repository."""


class NoNumberField(Failure):
    """The settings file maps no server field for the number."""


class WrongField(Failure):
    """A line of the settings file's field map names no field of the Feature type."""


class Creator(Protocol):
    """What the create step needs from the server."""

    def type_fields(self, project: str, kind: str) -> list[dict[str, Any]]:
        """Return the fields of a work item type, each with its name and reference name."""
        ...

    def find_by_field(
        self, project: str, kind: str, name: str, values: list[str]
    ) -> dict[str, int]:
        """Return number to id for the values found."""
        ...

    def create_work_item(self, project: str, kind: str, fields: dict[str, Any]) -> int:
        """Create the work item and return its id."""
        ...

    def repository(self, project: str, name: str) -> tuple[str, str]:
        """Return the repository id and the project id."""
        ...

    def ref(self, project: str, repository_id: str, branch: str) -> str | None:
        """Return the branch's commit, or None when the branch is absent."""
        ...

    def create_branch(self, project: str, repository_id: str, name: str, commit: str) -> None:
        """Create the branch at the commit."""
        ...

    def add_relation(self, work_item_id: int, rel: str, url: str, name: str) -> None:
        """Add a relation to the work item."""
        ...


@dataclass
class Row:
    """One change request's outcome in a create run."""

    number: str
    outcome: str
    feature_id: int | None = None
    branch: str = "none"
    reason: str = ""
    absent_fields: list[str] = field(default_factory=list)


@dataclass
class Report:
    """The outcome of a create run."""

    dry_run: bool
    rows: list[Row] = field(default_factory=list)

    def refused(self) -> bool:
        """Return whether any create was refused."""
        return any(r.outcome == "refused" or r.branch == "refused" for r in self.rows)

    def skipped(self) -> bool:
        """Return whether a change request was left out for having no category."""
        return any(r.outcome == "skipped" for r in self.rows)


def text(report: Report) -> str:
    """Render the report for a person."""
    lines = ["Create Features" + (" (dry run, nothing sent)" if report.dry_run else "")]
    for row in report.rows:
        line = f"{row.number}: {row.outcome}"
        if row.feature_id:
            line += f" {row.feature_id}"
        if row.reason:
            line += f" ({row.reason})"
        if row.branch != "none":
            line += f", branch {row.branch}"
        if row.absent_fields:
            line += ", absent fields " + ", ".join(row.absent_fields)
        lines.append(line)
    if not report.rows:
        lines.append("No change request in the store; run cm intake convert")
    return "\n".join(lines)


def as_json(report: Report) -> str:
    """Render the report as JSON."""
    return json.dumps(asdict(report), indent=2)


def _branch(
    settings: settings_module.Settings,
    creator: Creator,
    feature_id: int,
    repo: tuple[str, str] | None,
    commit: str | None,
    dry_run: bool,
) -> tuple[str, str]:
    """Create and link the feature branch; return the branch outcome and a reason."""
    if repo is None or commit is None:
        return "none", ""
    _, project = settings.require_work_tracking()
    repository_id, project_id = repo
    name = str(feature_id)
    if creator.ref(project, repository_id, name):
        return "found", ""
    if dry_run:
        return "to create", ""
    try:
        creator.create_branch(project, repository_id, name, commit)
    except BranchRefused as error:
        return "refused", str(error)
    creator.add_relation(
        feature_id,
        "ArtifactLink",
        f"vstfs:///Git/Ref/{project_id}%2F{repository_id}%2FGB{name}",
        "Branch",
    )
    return "created", ""


def _wrong_fields(settings: settings_module.Settings, found: list[dict[str, Any]]) -> list[str]:
    """Return a message for each field map line whose value is no reference name of the type."""
    pairs = [(str(f.get("name", "")), str(f.get("referenceName", ""))) for f in found]
    references = {reference for _, reference in pairs}
    spelled = {reference.casefold(): reference for _, reference in pairs}
    shown = {name.casefold(): reference for name, reference in pairs}
    kind = settings.feature_type
    messages = []
    for export_field, value in settings.field_map.items():
        if value in references:
            continue
        if value.casefold() in spelled:
            reason = f"the server spells the reference name {spelled[value.casefold()]}"
        elif value.casefold() in shown:
            reason = (
                f"{value} is the name the {kind} form shows; "
                f"type the reference name {shown[value.casefold()]}"
            )
        else:
            reason = (
                f"the {kind} type has no field with the reference name {value}; "
                f"cm record fields {kind} lists the reference names"
            )
        messages.append(f'Settings file intake.fields "{export_field}" = "{value}": {reason}')
    return messages


def _html(text: str) -> str:
    """Return the text as the paragraphs of a work item's description."""
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    return "".join(
        "<p>" + "<br>".join(html.escape(line) for line in p.splitlines()) + "</p>"
        for p in paragraphs
    )


def run(
    settings: settings_module.Settings, creator: Creator, folder: Path, dry_run: bool
) -> Report:
    """Create a Feature and a branch for each change request with no Feature.

    A change request that the conversion recorded as work on another repository gets its
    Feature and no branch, with the repository to run the command for.

    Raises WrongField, before any create, when a field map line names no field of the type.
    """
    _, project = settings.require_work_tracking()
    settings.require_intake()
    if settings.repository:
        settings.require_repository()
    number_field = settings.field_map.get(settings.number_field)
    if not number_field:
        raise NoNumberField(f"Settings file maps no server field for {settings.number_field}")
    report = Report(dry_run=dry_run)
    store.create(folder)
    with store.connect(folder):
        session = records.current()
        all_rows = [
            (
                r["number"],
                r["title"],
                r["fields"],
                r["feature_id"],
                r["category"] or "",
                r["description"] or "",
                r["requirement_id"] or "",
                r["repository"] or "",
            )
            for r in sorted(session.facts.rows("change_request"), key=lambda r: r["number"])
        ]
        elsewhere = {
            row[0]: row[7]
            for row in all_rows
            if row[7]
            and settings.repository
            and settings_module.folded(row[7]) != settings_module.folded(settings.repository)
        }

        def branched(number: str, feature_id: int) -> tuple[str, str]:
            """Make the branch in the change request's own repository, or say where that is."""
            if number in elsewhere:
                other = elsewhere[number]
                return "none", f"its work is on {other}; run with --repository {other}"
            return _branch(settings, creator, feature_id, repo, commit, dry_run)

        if settings.categories:
            report.rows += [
                Row(row[0], "skipped", None, "none", "no category")
                for row in all_rows
                if not row[4]
            ]
            all_rows = [row for row in all_rows if row[4]]
        if not all_rows:
            return report
        wrong = _wrong_fields(settings, creator.type_fields(project, settings.feature_type))
        if wrong:
            raise WrongField("\n".join(wrong))
        pending = [(*row[:3], row[5], row[6]) for row in all_rows if row[3] is None]
        repo = None
        commit = None
        if settings.repository:
            repo = creator.repository(project, settings.repository)
            commit = creator.ref(project, repo[0], settings.integration_branch)
            if commit is None:
                raise NoBranch(
                    f"Branch {settings.integration_branch} is not in {settings.repository}"
                )
        found = creator.find_by_field(
            project, settings.feature_type, number_field, [row[0] for row in pending]
        )
        for number, _, _, feature_id, *_ in all_rows:
            if feature_id is not None:
                branch, reason = branched(number, feature_id)
                report.rows.append(Row(number, "found", feature_id, branch, reason))
        for number, title, stored_fields, description, requirement in pending:
            values: dict[str, str] = json.loads(stored_fields or "{}")
            if number in found:
                feature_id = found[number]
                if not dry_run:
                    session.facts.update(
                        "change_request", {"number": number}, {"feature_id": feature_id}
                    )
                    session.commit()
                branch, reason = branched(number, feature_id)
                report.rows.append(Row(number, "found", feature_id, branch, reason))
                continue
            absent = [
                name
                for name in settings.field_map
                if name != settings.number_field and name not in values
            ]
            if dry_run:
                planned = "to create" if repo and number not in elsewhere else "none"
                report.rows.append(Row(number, "to create", None, planned, "", absent))
                continue
            fields: dict[str, Any] = {"System.Title": f"{number} {title}", number_field: number}
            fields.update(
                {
                    settings.field_map[name]: value
                    for name, value in values.items()
                    if name in settings.field_map
                }
            )
            if description:
                fields["System.Description"] = _html(description)
            if settings.atc_requirement_field and requirement:
                fields[settings.atc_requirement_field] = requirement
            try:
                feature_id = creator.create_work_item(project, settings.feature_type, fields)
            except ServerError as error:
                report.rows.append(Row(number, "refused", None, "none", str(error), absent))
                continue
            # kept at once: the Feature now exists on the server, whatever happens next
            session.facts.update("change_request", {"number": number}, {"feature_id": feature_id})
            session.commit()
            branch, reason = branched(number, feature_id)
            report.rows.append(Row(number, "created", feature_id, branch, reason, absent))
    report.rows.sort(key=lambda r: r.number)
    return report
