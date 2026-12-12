"""Run the status verbs: each takes the parsed arguments and returns the exit code and text."""

import argparse
import json
import os
from datetime import UTC, datetime
from typing import Any

from cmkit import api, table
from cmkit import workspace as workspace_module
from cmkit.document import submissions
from cmkit.status import changes as status_changes
from cmkit.status import code_count as status_code_count
from cmkit.status import code_report as status_code_report
from cmkit.status import commitment as status_commitment
from cmkit.status import delivery as status_delivery
from cmkit.status import design as status_design
from cmkit.status import engineering as status_engineering
from cmkit.status import evidence as status_evidence
from cmkit.status import file_status as status_file_status
from cmkit.status import lines as status_lines
from cmkit.status import matrix as status_matrix
from cmkit.status import metrics as status_metrics
from cmkit.status import parents as status_parents
from cmkit.status import predictability as status_predictability
from cmkit.status import problems as status_problems
from cmkit.status import quality as status_quality
from cmkit.status import requirement_changes as status_requirement_changes
from cmkit.status import reviews as status_reviews
from cmkit.status import screening as status_screening
from cmkit.status import trace_command, traces
from cmkit.store import store


def _unflagged(rows: list[dict[str, Any]]) -> bool:
    return False


def _of(contract: str, order: str) -> str:
    return f" of {submissions.where(contract, order)}" if contract or order else ""


TRACES = {
    "unimplemented": traces.unimplemented,
    "test-trace": traces.test_trace,
    "requirements-trace": status_matrix.requirements_trace,
    "matrix": status_matrix.matrix,
    "requirement-changes": status_requirement_changes.changes,
}


def changes(args: argparse.Namespace) -> tuple[int, str]:
    """Report each change's status."""
    s = api.settings_of(args)
    return api.run_report(
        s,
        "changes",
        status_changes.COLUMNS,
        lambda: status_changes.rows(s, s.folder, kind=args.type, state=args.state),
        _unflagged,
        args.json,
    )


def approved(args: argparse.Namespace) -> tuple[int, str]:
    """List the approved changes."""
    s = api.settings_of(args)
    if args.iteration and workspace_module.store(s.folder).is_file():
        store.create(s.folder, api.branch_owners(s))
    return api.run_report(
        s,
        "approved",
        status_changes.APPROVED_COLUMNS,
        lambda: status_changes.approved(s, s.folder, args.iteration),
        _unflagged,
        args.json,
    )


def planned(args: argparse.Namespace) -> tuple[int, str]:
    """List the changes planned for an iteration."""
    s = api.settings_of(args)
    if workspace_module.store(s.folder).is_file():
        store.create(s.folder, api.branch_owners(s))
    return api.run_report(
        s,
        "planned",
        status_changes.PLANNED_COLUMNS,
        lambda: status_changes.planned(s, s.folder, args.iteration),
        lambda rows: not rows,
        args.json,
    )


def design_documents(args: argparse.Namespace) -> tuple[int, str]:
    """List the Features with no design document."""
    s = api.settings_of(args)
    return api.run_report(
        s,
        "design-documents",
        status_design.COLUMNS,
        lambda: status_design.features(s, s.folder),
        bool,
        args.json,
    )


def lines(args: argparse.Namespace) -> tuple[int, str]:
    """Count the lines of code changed, or record a line's month in the warehouse."""
    settings = api.settings_on(args)
    mode = status_code_count.modes(
        args.month, args.release_end, args.report, args.release, args.period
    )
    if mode == "report":
        return status_code_report.command(
            settings,
            args.months,
            args.repository and settings.repository,
            args.branch,
            args.json,
            os.environ,
        )
    if mode in ("month", "release-end"):
        return status_code_count.command(
            settings,
            mode,
            args.month or args.release_end,
            args.commit if mode == "month" else args.start,
            args.release,
            args.branch,
            args.json,
            os.environ,
            churn=args.churn,
            modified=args.modified,
        )
    return status_lines.command(settings, args.release, args.period, args.json)


def commitment(args: argparse.Namespace) -> tuple[int, str]:
    """List the Features a program increment committed to."""
    return status_commitment.command(
        api.settings_of(args), args.pi, args.area, args.json, os.environ
    )


def predictability(args: argparse.Namespace) -> tuple[int, str]:
    """Count each team's PI predictability."""
    return status_predictability.command(
        api.settings_of(args), args.pi, args.area, args.json, os.environ
    )


def problems(args: argparse.Namespace) -> tuple[int, str]:
    """List the problems."""
    return status_problems.problems_command(api.settings_of(args), args.area, args.json, os.environ)


def pareto(args: argparse.Namespace) -> tuple[int, str]:
    """Count the problems by cause."""
    return status_problems.pareto_command(
        api.settings_of(args), args.release, args.area, args.json, os.environ
    )


def screening(args: argparse.Namespace) -> tuple[int, str]:
    """Screen the open problems."""
    return status_screening.command(
        api.settings_of(args), args.since, args.area, args.json, os.environ
    )


def metrics(args: argparse.Namespace) -> tuple[int, str]:
    """Count the work metrics."""
    return status_metrics.command(
        api.settings_of(args), args.iteration, args.period, args.area, args.json, os.environ
    )


def engineering(args: argparse.Namespace) -> tuple[int, str]:
    """Count the engineering metrics."""
    return status_engineering.command(
        api.settings_of(args), args.iteration, args.period, args.repository, args.json, os.environ
    )


def delivery(args: argparse.Namespace) -> tuple[int, str]:
    """Count the release and delivery metrics."""
    return status_delivery.command(
        api.settings_of(args), args.iteration, args.period, args.json, os.environ
    )


def release_quality(args: argparse.Namespace) -> tuple[int, str]:
    """Count the release quality metrics."""
    return status_quality.command(
        api.settings_of(args), args.iteration, args.period, args.json, os.environ
    )


def evidence(args: argparse.Namespace) -> tuple[int, str]:
    """Assemble a deliverable's evidence."""
    s = api.settings_of(args)
    at = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    if workspace_module.store(s.folder).is_file():
        store.create(s.folder, api.branch_owners(s))
    contract = submissions.chosen(s.document_contract, args.contract)
    found = status_evidence.rows(s.folder, args.deliverable, contract, args.order)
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


def reviews(args: argparse.Namespace) -> tuple[int, str]:
    """Report the completed pull requests' votes."""
    s = api.settings_on(args)
    return api.run_report(
        s,
        "reviews",
        status_reviews.COLUMNS,
        lambda: status_reviews.rows(s, s.folder),
        status_reviews.flagged,
        args.json,
    )


def file_status(args: argparse.Namespace) -> tuple[int, str]:
    """Report the integration branch's files, or one release's, with each last change."""
    s = api.settings_on(args)
    return trace_command.run(
        s,
        "file-status",
        args.release or "",
        lambda: status_file_status.report(s, s.folder, args.release, args.since, args.iteration),
        args.json,
    )


def trace(args: argparse.Namespace) -> tuple[int, str]:
    """Run the trace report the verb names, from TRACES."""
    s = api.settings_of(args)
    report = TRACES[args.verb]
    return trace_command.run(
        s, args.verb, args.tag, lambda: report(s, s.folder, args.tag), args.json
    )


def parents(args: argparse.Namespace) -> tuple[int, str]:
    """List each requirement's parent paragraph."""
    s = api.settings_on(args)
    return trace_command.run(
        s, "parents", args.tag, lambda: status_parents.parents(s, s.folder, args.tag), args.json
    )
