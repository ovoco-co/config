"""The status module's verbs, with their help and the handler of each."""

from typing import Any

from cmkit import __version__

NAME = "status"
HELP = "the status reports, read from the CM database"
CM_KIT = f"=={__version__}"
LAYER = 6


def add_verbs(verbs: Any) -> dict[str, str]:
    """Add the status verbs, and return each verb's handler by name."""
    changes_parser = verbs.add_parser(
        "changes", help="report the state, approval, and work of each change"
    )
    changes_parser.add_argument("--type", help="list the changes of this work item type")
    changes_parser.add_argument("--state", help="list the changes in this state")
    approved_parser = verbs.add_parser(
        "approved", help="list the approved changes, oldest approval first"
    )
    approved_parser.add_argument("--iteration", help="list those under this iteration path")
    planned_parser = verbs.add_parser("planned", help="list the changes planned for an iteration")
    planned_parser.add_argument("--iteration", required=True, help="the iteration path")
    verbs.add_parser("design-documents", help="list the Features that name no design document")
    lines_parser = verbs.add_parser(
        "lines",
        help="count the source lines a release or a period changed, or record a line's month",
    )
    lines_parser.add_argument(
        "--release", help="the release's tag; with --month, the release the month is toward"
    )
    lines_parser.add_argument("--period", help="the first and last day, YYYY-MM-DD:YYYY-MM-DD")
    lines_parser.add_argument("--month", help="record the line's month, YYYY-MM, in the warehouse")
    lines_parser.add_argument(
        "--commit", help="the commit the month counts; the line's last month's when not given"
    )
    lines_parser.add_argument(
        "--release-end", help="record a release's tag on its branch in the warehouse"
    )
    lines_parser.add_argument(
        "--from",
        dest="start",
        help="the commit a release's change is counted from; its fork point when not given",
    )
    lines_parser.add_argument(
        "--report", action="store_true", help="print the monthly and release pages"
    )
    lines_parser.add_argument(
        "--months", type=int, default=12, help="with --report, the last months of each line"
    )
    lines_parser.add_argument(
        "--churn", action="store_true", help="add the merges' own lines added and removed"
    )
    lines_parser.add_argument(
        "--modified", action="store_true", help="add the estimate of lines modified"
    )
    lines_parser.add_argument("--branch", help="the line's branch; the integration branch")
    lines_parser.add_argument("--repository", help="a repository the settings file lists")
    metrics_parser = verbs.add_parser(
        "metrics", help="count an iteration's or a period's work metrics from the warehouse"
    )
    metrics_parser.add_argument("--iteration", help="the iteration path")
    metrics_parser.add_argument("--period", help="the first and last day, YYYY-MM-DD:YYYY-MM-DD")
    metrics_parser.add_argument("--area", help="the area path, which names a team")
    engineered = verbs.add_parser(
        "engineering",
        help="count the peer review, build health, and test coverage metrics from the warehouse",
    )
    engineered.add_argument("--iteration", help="the iteration path")
    engineered.add_argument("--period", help="the first and last day, YYYY-MM-DD:YYYY-MM-DD")
    engineered.add_argument("--repository", help="one repository the settings file names")
    delivered = verbs.add_parser(
        "delivery",
        help="count the releases, their failures, the lead time to the sites, and the deliverables",
    )
    delivered.add_argument("--iteration", help="the iteration path")
    delivered.add_argument("--period", help="the first and last day, YYYY-MM-DD:YYYY-MM-DD")
    assured = verbs.add_parser(
        "release-quality",
        help="count the releases' security and database findings and the sites' releases",
    )
    assured.add_argument("--iteration", help="the iteration path")
    assured.add_argument("--period", help="the first and last day, YYYY-MM-DD:YYYY-MM-DD")
    committed = verbs.add_parser(
        "commitment", help="list the Features a program increment committed to, from the warehouse"
    )
    committed.add_argument("--pi", required=True, help="the program increment's name")
    committed.add_argument("--area", help="the area path, which names a team")
    predicted = verbs.add_parser(
        "predictability",
        help="count each team's PI predictability from the objectives in the warehouse",
    )
    predicted.add_argument("--pi", required=True, help="the program increment's name")
    predicted.add_argument("--area", help="the area path, which names a team")
    listed_problems = verbs.add_parser(
        "problems",
        help="list the problems with their state, priority, and releases, from the warehouse",
    )
    listed_problems.add_argument("--area", help="the area path, which names a team")
    causes = verbs.add_parser(
        "pareto", help="count the problems by cause, largest first, from the warehouse"
    )
    causes.add_argument("--release", help="count the problems found in this release")
    causes.add_argument("--area", help="the area path, which names a team")
    screened = verbs.add_parser(
        "screening",
        help=(
            "screen the open problems for non-conformance and corrective action, from the warehouse"
        ),
    )
    screened.add_argument(
        "--since", help="count the shared causes of problems found since this day"
    )
    screened.add_argument("--area", help="the area path, which names a team")
    reviewed = verbs.add_parser("reviews", help="report the votes on each completed pull request")
    reviewed.add_argument("--repository", help="a repository the settings file lists")
    files = verbs.add_parser(
        "file-status",
        help="report each file of the integration branch with its last change and audit",
    )
    files.add_argument("--release", help="cover the commits this release's tag adds")
    files.add_argument("--since", help="with --release, the base release's tag")
    files.add_argument(
        "--iteration", help="the iteration path whose planned changes are the build list"
    )
    files.add_argument("--repository", help="a repository the settings file lists")
    evidenced = verbs.add_parser("evidence", help="assemble the evidence behind a deliverable")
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
        traced = verbs.add_parser(verb, help=text)
        traced.add_argument("tag", help="the release's tag")
    parented = verbs.add_parser(
        "parents", help="list each requirement's parent paragraph in a specification"
    )
    parented.add_argument("tag", nargs="?", default="", help="the release's tag")
    parented.add_argument(
        "--repository", help="a repository a code section names; default the code section's"
    )
    return {
        "changes": "cmkit.status.handlers:changes",
        "approved": "cmkit.status.handlers:approved",
        "planned": "cmkit.status.handlers:planned",
        "design-documents": "cmkit.status.handlers:design_documents",
        "lines": "cmkit.status.handlers:lines",
        "metrics": "cmkit.status.handlers:metrics",
        "engineering": "cmkit.status.handlers:engineering",
        "delivery": "cmkit.status.handlers:delivery",
        "release-quality": "cmkit.status.handlers:release_quality",
        "commitment": "cmkit.status.handlers:commitment",
        "problems": "cmkit.status.handlers:problems",
        "predictability": "cmkit.status.handlers:predictability",
        "pareto": "cmkit.status.handlers:pareto",
        "screening": "cmkit.status.handlers:screening",
        "reviews": "cmkit.status.handlers:reviews",
        "file-status": "cmkit.status.handlers:file_status",
        "evidence": "cmkit.status.handlers:evidence",
        "unimplemented": "cmkit.status.handlers:trace",
        "test-trace": "cmkit.status.handlers:trace",
        "requirements-trace": "cmkit.status.handlers:trace",
        "matrix": "cmkit.status.handlers:trace",
        "requirement-changes": "cmkit.status.handlers:trace",
        "parents": "cmkit.status.handlers:parents",
    }
