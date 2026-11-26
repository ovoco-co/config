"""The status module's verbs, with their help and the handler of each."""

from typing import Any

from cmkit import __version__

NAME = "status"
HELP = "the status reports, read from the store"
CM_KIT = f"=={__version__}"
LAYER = 6
COMMANDS = [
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
]


def add_verbs(verbs: Any) -> dict[str, str]:
    """Add the status verbs, and return each verb's handler by name."""
    changes_parser = verbs.add_parser("changes", help="report each change's status")
    changes_parser.add_argument("--type", help="list the changes of this work item type")
    changes_parser.add_argument("--state", help="list the changes in this state")
    approved_parser = verbs.add_parser("approved", help="list the approved changes")
    approved_parser.add_argument("--iteration", help="list those under this iteration path")
    planned_parser = verbs.add_parser("planned", help="list the changes planned for an iteration")
    planned_parser.add_argument("--iteration", required=True, help="the iteration path")
    verbs.add_parser("design-documents", help="list the Features with no design document")
    lines_parser = verbs.add_parser("lines", help="count the lines of code changed")
    lines_parser.add_argument("--release", help="the release's tag")
    lines_parser.add_argument("--period", help="the first and last day, YYYY-MM-DD:YYYY-MM-DD")
    lines_parser.add_argument("--repository", help="a repository the settings file lists")
    metrics_parser = verbs.add_parser("metrics", help="count the work metrics")
    metrics_parser.add_argument("--iteration", help="the iteration path")
    metrics_parser.add_argument("--period", help="the first and last day, YYYY-MM-DD:YYYY-MM-DD")
    metrics_parser.add_argument("--area", help="the area path, which names a team")
    engineered = verbs.add_parser("engineering", help="count the engineering metrics")
    engineered.add_argument("--iteration", help="the iteration path")
    engineered.add_argument("--period", help="the first and last day, YYYY-MM-DD:YYYY-MM-DD")
    engineered.add_argument("--repository", help="one repository the settings file names")
    delivered = verbs.add_parser("delivery", help="count the release and delivery metrics")
    delivered.add_argument("--iteration", help="the iteration path")
    delivered.add_argument("--period", help="the first and last day, YYYY-MM-DD:YYYY-MM-DD")
    assured = verbs.add_parser("release-quality", help="count the release quality metrics")
    assured.add_argument("--iteration", help="the iteration path")
    assured.add_argument("--period", help="the first and last day, YYYY-MM-DD:YYYY-MM-DD")
    committed = verbs.add_parser(
        "commitment", help="list the Features a program increment committed to"
    )
    committed.add_argument("--pi", required=True, help="the program increment's name")
    committed.add_argument("--area", help="the area path, which names a team")
    predicted = verbs.add_parser("predictability", help="count each team's PI predictability")
    predicted.add_argument("--pi", required=True, help="the program increment's name")
    predicted.add_argument("--area", help="the area path, which names a team")
    listed_problems = verbs.add_parser("problems", help="list the problems")
    listed_problems.add_argument("--area", help="the area path, which names a team")
    causes = verbs.add_parser("pareto", help="count the problems by cause")
    causes.add_argument("--release", help="count the problems found in this release")
    causes.add_argument("--area", help="the area path, which names a team")
    screened = verbs.add_parser("screening", help="screen the open problems")
    screened.add_argument(
        "--since", help="count the shared causes of problems found since this day"
    )
    screened.add_argument("--area", help="the area path, which names a team")
    reviewed = verbs.add_parser("reviews", help="report the completed pull requests' votes")
    reviewed.add_argument("--repository", help="a repository the settings file lists")
    evidenced = verbs.add_parser("evidence", help="assemble a deliverable's evidence")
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
    parented = verbs.add_parser("parents", help="list each requirement's parent paragraph")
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
        "evidence": "cmkit.status.handlers:evidence",
        "unimplemented": "cmkit.status.handlers:trace",
        "test-trace": "cmkit.status.handlers:trace",
        "requirements-trace": "cmkit.status.handlers:trace",
        "matrix": "cmkit.status.handlers:trace",
        "requirement-changes": "cmkit.status.handlers:trace",
        "parents": "cmkit.status.handlers:parents",
    }
