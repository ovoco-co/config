"""The release module's verbs, with their help and the handler of each."""

from typing import Any

from cmkit import __version__

NAME = "release"
HELP = "the releases, read from the tags in the store"
CM_KIT = f"=={__version__}"
LAYER = 3
COMMANDS = [
    ("release list", "list the tags as releases with their types"),
    ("release contents <tag>", "list the changes a release installs since the one before"),
    ("release audit <tag>", "judge each commit a release adds, and exit 1 on a failure"),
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
]


def add_verbs(verbs: Any) -> dict[str, str]:
    """Add the release verbs, and return each verb's handler by name."""
    verbs.add_parser("list", help="list the tags as releases")
    for verb, text in (
        ("contents", "list the changes a release installs"),
        ("audit", "judge each commit a release adds"),
    ):
        tagged = verbs.add_parser(verb, help=text)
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
    for verb, text, extra in (
        ("media", "record a release's media", "the folder with the media's files"),
        ("verify", "compare a copy of the media with the record", "the folder with the copy"),
        ("scans", "load a release's scan results", "the scans sheet, or a scanner's SARIF file"),
    ):
        shipped = verbs.add_parser(verb, help=text)
        shipped.add_argument("tag", help="the release's tag")
        shipped.add_argument("path", help=extra, nargs="+" if verb == "scans" else None)
        if verb != "verify":
            shipped.add_argument("--dry-run", action="store_true", help="print, write nothing")
        if verb == "scans":
            shipped.add_argument("--scanned-on", help="the day of the scan, for a SARIF file")
    excepted = verbs.add_parser("exception", help="record a scan exception")
    excepted.add_argument("tag", help="the release's tag")
    excepted.add_argument("--by", required=True, help="who granted the exception")
    excepted.add_argument("--reference", required=True, help="where the exception is written down")
    excepted.add_argument("--dry-run", action="store_true", help="check, write nothing")
    confirmed = verbs.add_parser("confirm", help="confirm the release's baseline")
    confirmed.add_argument("tag", help="the release's tag")
    confirmed.add_argument("--by", required=True, help="who confirms it")
    confirmed.add_argument("--reason", required=True, help="the reason, in a few words")
    confirmed.add_argument("--dry-run", action="store_true", help="check, write nothing")
    valued = verbs.add_parser("values", help="load the CMDB's release values sheet")
    valued.add_argument("path", help="the release values sheet, release-values.csv")
    valued.add_argument("--dry-run", action="store_true", help="check, write nothing")
    billed = verbs.add_parser("sbom", help="record a release's bill of materials")
    billed.add_argument("tag", help="the release's tag")
    billed.add_argument("path", nargs="?", help="the SPDX file; default the release build's")
    billed.add_argument("--dry-run", action="store_true", help="print, write nothing")
    billed.add_argument("--compare", metavar="EARLIER_TAG", help="list the packages that changed")
    billed.add_argument("--check", action="store_true", help="compare the packages with the CMDB")
    billed.add_argument("--media", action="store_true", help="compare the files with the media")
    described = verbs.add_parser("svd", help="write the release's SVD")
    described.add_argument("tag", help="the release's tag")
    declared = verbs.add_parser("problems", help="declare the problems it ships with")
    declared.add_argument("tag", help="the release's tag")
    declared.add_argument("--area", help="the area path of the release's product")
    declared.add_argument(
        "--again", action="store_true", help="declare anew, keeping the earlier declaration"
    )
    declared.add_argument("--by", help="who declares again")
    declared.add_argument("--reason", help="why the problems are declared again")
    declared.add_argument("--dry-run", action="store_true", help="check, write nothing")
    promoted = verbs.add_parser("promote", help="record the promotion decision")
    promoted.add_argument("tag", help="the release's tag")
    promoted.add_argument("--by", required=True, help="who decided")
    promoted.add_argument("--decision", required=True, help="the decision, in a few words")
    promoted.add_argument("--dry-run", action="store_true", help="check, write nothing")
    stated = verbs.add_parser("status", help="print a release's scans, media, promotion")
    stated.add_argument("tag", help="the release's tag")
    read_design = verbs.add_parser("design", help="read and keep a database's design")
    read_design.add_argument("tag", help="the release's tag")
    read_design.add_argument("--database", required=True, help="the designs section's name")
    read_design.add_argument(
        "--side", required=True, choices=("designed", "delivered"), help="which database to read"
    )
    read_design.add_argument("--dry-run", action="store_true", help="read, keep nothing")
    checked_design = verbs.add_parser(
        "design-check", help="compare the design and delivered databases"
    )
    checked_design.add_argument("tag", help="the release's tag")
    checked_design.add_argument("--database", required=True, help="the designs section's name")
    audited_design = verbs.add_parser(
        "design-audit", help="audit a release's database design against its scripts"
    )
    audited_design.add_argument("tag", help="the release's tag")
    audited_design.add_argument("--database", required=True, help="the designs section's name")
    audited_design.add_argument("--since", help="the earlier release's tag")
    return {
        "list": "cmkit.release.handlers:list_releases",
        "contents": "cmkit.release.handlers:contents",
        "audit": "cmkit.release.handlers:audit",
        "media": "cmkit.release.handlers:media",
        "verify": "cmkit.release.handlers:verify",
        "design": "cmkit.release.handlers:design",
        "design-check": "cmkit.release.handlers:design_check",
        "design-audit": "cmkit.release.handlers:design_audit",
        "scans": "cmkit.release.handlers:scans",
        "exception": "cmkit.release.handlers:exception",
        "confirm": "cmkit.release.handlers:confirm",
        "problems": "cmkit.release.handlers:problems",
        "values": "cmkit.release.handlers:values",
        "sbom": "cmkit.release.handlers:sbom",
        "svd": "cmkit.release.handlers:svd",
        "promote": "cmkit.release.handlers:promote",
        "status": "cmkit.release.handlers:status",
    }
