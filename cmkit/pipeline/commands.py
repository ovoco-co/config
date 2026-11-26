"""The pipeline module's verbs, with their help and the handler of each."""

from typing import Any

from cmkit import __version__

NAME = "pipeline"
HELP = "the steps a pipeline runs"
CM_KIT = f"=={__version__}"
LAYER = 4
COMMANDS = [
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
]


def add_verbs(verbs: Any) -> dict[str, str]:
    """Add the pipeline verbs, and return each verb's handler by name."""
    gate_parser = verbs.add_parser("gate", help="judge the built commit and exit 1 to stop")
    gate_parser.add_argument("--commit", help="the commit; default BUILD_SOURCEVERSION")
    gate_parser.add_argument("--no-load", action="store_true", help="judge from the store as it is")
    gate_parser.add_argument(
        "--stop", action="store_true", help="stop on a flagged commit inside a report period too"
    )
    gate_parser.add_argument(
        "--repository", help="the repository to judge; default BUILD_REPOSITORY_NAME in a build"
    )
    checked = verbs.add_parser(
        "release-check", help="judge the release of the build's tag and exit 1 to stop"
    )
    checked.add_argument("--tag", help="the release's tag; default from BUILD_SOURCEBRANCH")
    checked.add_argument("--no-load", action="store_true", help="judge from the store as it is")
    link_parser = verbs.add_parser("link", help="link a pull request to its change")
    link_parser.add_argument("--pull-request", type=int, required=True, help="the pull request id")
    link_parser.add_argument("--dry-run", action="store_true", help="print what would be linked")
    link_parser.add_argument(
        "--repository",
        help="the pull request's repository; default BUILD_REPOSITORY_NAME in a build",
    )
    taken = verbs.add_parser(
        "decisions", help="take the decisions file from the integration branch"
    )
    taken.add_argument(
        "--repository", help="the build's repository; default BUILD_REPOSITORY_NAME in a build"
    )
    audited = verbs.add_parser("audit", help="audit the completed pull requests")
    made = verbs.add_parser("create", help="make the pull request pipeline")
    made.add_argument("--branch", required=True, help="the branch with cm-pipeline.yml")
    made.add_argument("--write", action="store_true", help="make what is absent")
    made.add_argument("--file", default="cm-pipeline.yml", help="the pipeline file")
    made.add_argument("--name", help="the pipeline's name; default the policies section's")
    made.add_argument(
        "--repository", help="the repository whose pipeline to make; default the code section's"
    )
    readied = verbs.add_parser(
        "ready", help="whether a repository's integration branch is ready for new work"
    )
    readied.add_argument("--repository", required=True, help="the repository to check")
    readied.add_argument("--feature", type=int, help="a Feature whose approval to check too")
    verbs.add_parser("definitions", help="list every pipeline that runs ATC")
    checked = verbs.add_parser("policies", help="check the integration branch's policies")
    checked.add_argument("--write", action="store_true", help="add the absent policies")
    collected = verbs.add_parser("collect", help="load ATC's run records")
    collected.add_argument("--dry-run", action="store_true", help="report and write nothing")
    collected.add_argument(
        "--reload", action="store_true", help="read the evidence of each stored run again"
    )
    ran = verbs.add_parser("runs", help="list the ATC runs")
    ran.add_argument("--verify", action="store_true", help="check each run's evidence files")
    templated = verbs.add_parser("template", help="print the pipeline definition")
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
    audited.add_argument(
        "--repository", help="a repository a code section names; default the code section's"
    )
    return {
        "gate": "cmkit.pipeline.handlers:gate",
        "release-check": "cmkit.pipeline.handlers:release_check",
        "link": "cmkit.pipeline.handlers:link",
        "decisions": "cmkit.pipeline.handlers:decisions",
        "audit": "cmkit.pipeline.handlers:audit",
        "policies": "cmkit.pipeline.handlers:policies",
        "ready": "cmkit.pipeline.handlers:ready",
        "definitions": "cmkit.pipeline.handlers:definitions",
        "create": "cmkit.pipeline.handlers:create",
        "collect": "cmkit.pipeline.handlers:collect",
        "runs": "cmkit.pipeline.handlers:runs",
        "template": "cmkit.pipeline.handlers:template",
    }
