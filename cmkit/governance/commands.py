"""The governance module's verbs, with their help and the handler of each."""

from typing import Any

from cmkit import __version__

NAME = "governance"
HELP = "findings, acceptances, and approvals"
CM_KIT = f"=={__version__}"
LAYER = 4
APPROVAL_KINDS = (
    "change",
    "service change",
    "transfer",
    "document revision",
    "finding accepted",
    "commit accepted",
    "acceptance",
    "baseline confirmed",
)
COMMANDS = [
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
]


def add_verbs(verbs: Any) -> dict[str, str]:
    """Add the governance verbs, and return each verb's handler by name."""
    found = verbs.add_parser("findings", help="list a release's findings")
    found.add_argument("tag", help="the release's tag")
    found.add_argument("--since", help="the earlier release's tag")
    owned = verbs.add_parser("assign", help="give a finding an owner and a due date")
    accepted = verbs.add_parser("accept", help="record the acceptance of a finding")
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
    ruled = verbs.add_parser(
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
    settled = verbs.add_parser("settle", help="accept a commit the gate judges in a repository")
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
    listed = verbs.add_parser(
        "settled", help="list the accepted commits on a repository's integration branch"
    )
    measured = verbs.add_parser(
        "measures", help="print a release's governance measures, or their trend"
    )
    measured.add_argument("tag", nargs="?", help="the release's tag")
    measured.add_argument(
        "--trend", action="store_true", help="each release's flagged commits and findings"
    )
    closing = verbs.add_parser(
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
    written = verbs.add_parser(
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
    signed = verbs.add_parser("approvals", help="list the approvals the record has")
    signed.add_argument("--kind", choices=APPROVAL_KINDS, help="list the approvals of this kind")
    return {
        "findings": "cmkit.governance.handlers:findings",
        "assign": "cmkit.governance.handlers:assign",
        "accept": "cmkit.governance.handlers:accept",
        "approvals": "cmkit.governance.handlers:approvals",
        "control": "cmkit.governance.handlers:control",
        "settle": "cmkit.governance.handlers:settle",
        "settled": "cmkit.governance.handlers:settled",
        "decisions": "cmkit.governance.handlers:decisions",
        "close": "cmkit.governance.handlers:close",
        "measures": "cmkit.governance.handlers:measures",
    }
