"""The warehouse's tables: a dimension per configuration item type, the facts, and load control."""

from dataclasses import dataclass, field

# The table parts are kit-core's, named here so the warehouse's callers keep their imports
from kitcore.sqlserver_tables import Column as Column
from kitcore.sqlserver_tables import Index as Index
from kitcore.sqlserver_tables import Key as Key
from kitcore.sqlserver_tables import Listing
from kitcore.sqlserver_tables import Table as Table

INDEXED_TEXT = "nvarchar(255)"
KINDS = {"int": "number", "bit": "flag", "date": "date"}
TYPES = {
    "text": "nvarchar(max)",
    "number": "int",
    "flag": "bit",
    "date": "date",
    "reference": INDEXED_TEXT,
    "references": "nvarchar(max)",
}
DIMENSIONS_WRITER = "Written by cm warehouse dimensions."
FACTS_WRITER = "Written by cm warehouse facts."
STATUSES = ("current", "retired", "unknown")
OWN = ("id", "name", "created_at", "updated_at")
TAKEN = ("natural_key", "name", "effective_from", "effective_to", "is_current", "row_status")
DIMENSIONS = (
    ("dim_system", "system"),
    ("dim_software", "software"),
    ("dim_product_version", "version"),
    ("dim_site", "actual_location"),
    ("dim_site_system", "fielded_capability"),
    ("dim_capability_configuration", "capability_configuration"),
    ("dim_information", "information"),
    ("dim_service", "service"),
)


HISTORY = (
    Column("effective_from", "datetime2", False, "When the row came into effect"),
    Column(
        "effective_to",
        "datetime2",
        True,
        "When a later row or the retirement took its place, NULL while it is in effect",
    ),
    Column("is_current", "bit", False, "1 for the row in effect now"),
    Column("row_status", "nvarchar(16)", False, "current, retired, or unknown"),
)


PROVENANCE = (
    Column(
        "evidence_origin",
        "nvarchar(16)",
        False,
        "observed: a record of this workspace, from the kit",
    ),
    Column(
        "observed_in_run",
        INDEXED_TEXT,
        True,
        "The record export the row came from, by its workspace and time",
    ),
    Column(
        "network",
        "nvarchar(16)",
        True,
        "The network whose record export the row came from, as its manifest names it",
    ),
    Column(
        "workspace",
        "nvarchar(64)",
        True,
        "The workspace whose record export the row came from, as its manifest names it",
    ),
)


@dataclass(frozen=True)
class Attribute:
    """An attribute of a dimension: its column, its kind, where the CM tables keep it, and keys."""

    column: str
    kind: str
    source: str
    targets: tuple[tuple[str, str], ...] = ()


@dataclass(frozen=True)
class Dimension:
    """A dimension: its table, the CM table it is read from, and its attributes."""

    table: str
    source: str
    attributes: tuple[Attribute, ...] = ()
    # a dimension read from one workspace's record export keeps its rows apart by network and
    # workspace, as the facts do; one read from the CM tables is shared
    scoped: bool = False

    @property
    def key(self) -> str:
        """Return the surrogate key's column."""
        return f"{self.table}_key"


def either_of(cm: Listing, source: str) -> dict[str, tuple[tuple[str, str], ...]]:
    """Return each attribute whose key columns a check holds to one filled, with those columns.

    The check `ck_<table>__<attribute>` holds the key columns `<attribute>_<target>_id`, taken in
    the table's column order.
    """
    held = cm.tables[source]
    prefix = f"ck_{source}__"
    found = {}
    for check in sorted(c for c in held.checks if c.startswith(prefix)):
        attribute = check.removeprefix(prefix)
        found[attribute] = tuple(
            (column, held.references[column])
            for column in held.columns
            if column == f"{attribute}_{held.references.get(column)}_id"
        )
    return found


def attributes_of(cm: Listing, source: str) -> tuple[Attribute, ...]:
    """Return the attributes of a CM table, the record's own columns left out."""
    held = cm.tables[source]
    either = either_of(cm, source)
    first = {targets[0][0]: attribute for attribute, targets in either.items() if targets}
    grouped = {column for targets in either.values() for column, _ in targets}
    found = []
    for column in held.columns:
        if column in OWN:
            continue
        if column in first:
            found.append(
                Attribute(first[column], "reference", first[column], either[first[column]])
            )
        elif column in grouped:
            continue
        elif column in held.references:
            target = ((column, held.references[column]),)
            found.append(Attribute(column.removesuffix("_id"), "reference", column, target))
        elif held.columns[column][0] in KINDS:
            found.append(Attribute(column, KINDS[held.columns[column][0]], column))
        elif held.columns[column][0].startswith("nvarchar("):
            found.append(Attribute(column, "text", column))
    prefix = f"{source}__"
    for link, listed in cm.tables.items():
        if link.startswith(prefix) and listed.references.get("source_id") == source:
            targets = tuple((c, t) for c, t in listed.references.items() if c != "source_id")
            found.append(Attribute(link.removeprefix(prefix), "references", link, targets))
    return tuple(a for a in found if a.column not in TAKEN)


def written(description: str | None, writer: str) -> str:
    """Return a table's description with the sentence naming the loader that writes it."""
    stated = (description or "").strip().rstrip(".")
    return f"{stated}. {writer}" if stated else writer


def description_of(cm: Listing, source: str, attribute: Attribute) -> str:
    """Return an attribute column's description: the CM tables', else its name in words."""
    if attribute.kind == "references":
        stated = cm.tables[attribute.source].description
    else:
        stated = cm.tables[source].column_descriptions.get(attribute.source)
    return stated or attribute.column.replace("_", " ")


def dimension_table(cm: Listing, dimension: Dimension, schema: str) -> Table:
    """Return a dimension's table, its descriptions from the CM table it is read from."""
    return _dimension_table(
        dimension,
        schema,
        written(cm.tables[dimension.source].description, DIMENSIONS_WRITER),
        [description_of(cm, dimension.source, a) for a in dimension.attributes],
        INDEXED_TEXT,
    )


PATH_TEXT = "nvarchar(512)"
SOURCE = (
    Column("network", "nvarchar(16)", True, "The network of the workspace whose export it is"),
    Column("workspace", "nvarchar(64)", True, "The workspace whose export it is"),
)
FROM_EXPORT: tuple[tuple[Dimension, str, list[str]], ...] = (
    (
        Dimension(
            "dim_iteration",
            "iteration",
            (
                Attribute("start", "date", "start"),
                Attribute("finish", "date", "finish"),
                Attribute("increment", "reference", "increment"),
            ),
            scoped=True,
        ),
        "An iteration of the project, with its first and last day, from the record export.",
        [
            "Its first day",
            "Its last day",
            "The program increment the settings file names whose iteration holds it",
        ],
    ),
    (
        Dimension("dim_area_path", "work_item", scoped=True),
        "An area path the work items name, which names a team, from the record export.",
        [],
    ),
)


def export_dimension_table(
    dimension: Dimension, description: str, attributes: list[str], schema: str
) -> Table:
    """Return the table of a dimension read from the record export, with its descriptions."""
    return _dimension_table(
        dimension, schema, written(description, FACTS_WRITER), attributes, PATH_TEXT
    )


def _dimension_table(
    dimension: Dimension, schema: str, description: str, attributes: list[str], width: str
) -> Table:
    """Return a dimension's table, with its history columns, indexes, and status check."""
    columns = (
        Column(dimension.key, "int IDENTITY(1,1)", False, "The row's key. -1 is the unknown row"),
        Column(
            "natural_key",
            width,
            False,
            "The Name in lower case with outer spaces taken off, which a fact joins by",
        ),
        Column("name", width, False, "The Name as the record spells it"),
        *(SOURCE if dimension.scoped else ()),
        *(
            Column(a.column, TYPES[a.kind], True, said)
            for a, said in zip(dimension.attributes, attributes, strict=True)
        ),
        *HISTORY,
    )
    statuses = ", ".join(f"'{s}'" for s in STATUSES)
    name = dimension.table
    current_by = ("network", "workspace") if dimension.scoped else ()
    return Table(
        schema,
        name,
        "dimension",
        description,
        columns,
        (f"pk_{name}", (dimension.key,)),
        (
            Index(f"ux_{name}__current", (*current_by, "natural_key"), True, "[is_current] = 1"),
            Index(f"ix_{name}__natural_key", ("natural_key", "effective_from"), False),
        ),
        (),
        ((f"ck_{name}__row_status", f"[row_status] IN ({statuses})"),),
    )


def fact_table(
    schema: str,
    name: str,
    description: str,
    columns: list[Column],
    identity: tuple[str, ...],
    targets: tuple[str, ...] = (),
) -> Table:
    """Return a fact's table: its key, its columns, its identity, and a key per dimension."""
    keyed = (
        Column(f"{name}_key", "int IDENTITY(1,1)", False, "The row's key"),
        *columns,
        *PROVENANCE,
    )
    indexes = [
        Index(f"ux_{name}__network_workspace_identity", ("network", "workspace", *identity), True)
    ]
    indexes += [Index(f"ix_{name}__{target}", (f"{target}_key",), False) for target in targets]
    keys = tuple(
        Key(f"fk_{name}__{target}", f"{target}_key", target, f"{target}_key") for target in targets
    )
    return Table(
        schema,
        name,
        "fact",
        description,
        keyed,
        (f"pk_{name}", (f"{name}_key",)),
        tuple(indexes),
        keys,
        replaces=(f"ux_{name}__identity", f"ux_{name}__network_identity"),
    )


def value_columns() -> list[Column]:
    """Return the columns of the values a revision has that the metrics count."""
    return [
        Column("iteration_path", "nvarchar(512)", True, "The iteration the work item was in"),
        Column("area_path", "nvarchar(512)", True, "The area path, which names the team"),
        Column("story_points", "decimal(9,2)", True, "The story points, where the type has them"),
        Column("severity", "nvarchar(64)", True, "The severity, where the type has it"),
        Column(
            "state_category",
            "nvarchar(32)",
            True,
            "Proposed, InProgress, Resolved, Completed, or Removed, as the server gave the state",
        ),
        Column("title", "nvarchar(512)", True, "The work item's title"),
        Column(
            "planned_increment",
            "nvarchar(128)",
            True,
            "The program increment, from the field the planned_increment_field line names",
        ),
        Column(
            "change_type",
            "nvarchar(128)",
            True,
            "The change request type, which intake.categories maps to ER or DR",
        ),
        Column("cause", "nvarchar(128)", True, "The cause, from the field cause_field names"),
        Column(
            "board_priority",
            "nvarchar(64)",
            True,
            "The board's priority, from the field board_priority_field names",
        ),
        Column(
            "found_in_release",
            "nvarchar(255)",
            True,
            "The release it was found in, from the field found_in_release_field names",
        ),
        Column("duplicate_of", "int", True, "The work item its Duplicate Of link names"),
    ]


def revisions_table(schema: str) -> Table:
    """Return the fact of each revision of a work item, with the values the metrics count."""
    return fact_table(
        schema,
        "fact_work_item_revision",
        f"One row per revision of a work item, from the record export. {FACTS_WRITER}",
        [
            Column("work_item_number", "int", False, "The work item"),
            Column("revision", "int", False, "The revision"),
            Column("changed_at", "datetime2", True, "When the revision was made, in UTC"),
            Column("work_item_type", "nvarchar(128)", True, "What kind of work item it is"),
            Column("state", "nvarchar(128)", True, "Its state at this revision"),
            Column(
                "parent_number",
                "int",
                True,
                "The work item's parent at this revision. NULL for a work item with none",
            ),
            *value_columns(),
        ],
        ("work_item_number", "revision"),
    )


def transitions_table(schema: str) -> Table:
    """Return the fact of a work item's state changes."""
    return fact_table(
        schema,
        "fact_work_item_transition",
        f"One row per state change of a work item, from the record export. {FACTS_WRITER}",
        [
            Column("work_item_number", "int", False, "The work item that moved"),
            Column("revision", "int", False, "The work item's revision this move is"),
            Column("work_item_type", "nvarchar(128)", True, "What kind of work item it is"),
            Column(
                "from_state",
                "nvarchar(128)",
                True,
                "The state it left. NULL for the move that created it",
            ),
            Column("to_state", "nvarchar(128)", True, "The state it moved to"),
            Column("changed_at", "datetime2", True, "When the move happened, in UTC"),
            Column("changed_by", INDEXED_TEXT, True, "Who moved it, as the server names them"),
            Column(
                "parent_number",
                "int",
                True,
                "The work item's parent at this revision. NULL for a work item with none",
            ),
            *value_columns(),
        ],
        ("work_item_number", "revision"),
    )


def objectives_table(schema: str) -> Table:
    """Return the fact of the PI objectives, one row for each objective and load."""
    return fact_table(
        schema,
        "fact_pi_objective",
        f"One row per PI objective and load of the release train's sheet. {FACTS_WRITER}",
        [
            Column("increment", "nvarchar(128)", False, "The program increment"),
            Column("area_path", INDEXED_TEXT, False, "The team's area path"),
            Column("objective", "nvarchar(300)", False, "The objective"),
            Column("committed", "bit", False, "1 for a committed objective"),
            Column("planned", "int", False, "The business value planned, from 1 to 10"),
            Column("achieved", "int", True, "The business value achieved, where assessed"),
            Column("loaded_at", "datetime2", False, "When the load read the sheet, in UTC"),
        ],
        ("increment", "area_path", "objective", "loaded_at"),
    )


def measures_table(schema: str) -> Table:
    """Return the fact of the ATC measures, one row for each run and measure."""
    return fact_table(
        schema,
        "fact_atc_measure",
        "One row per ATC run and measure: a numeric field of a summary export the run stored."
        f" {FACTS_WRITER}",
        [
            Column("project", INDEXED_TEXT, True, "The project the pipeline is in"),
            Column("repository", INDEXED_TEXT, False, "The repository the run examined"),
            Column("build_id", "nvarchar(64)", False, "The build's id"),
            Column("job_attempt", "int", False, "The attempt of the job that produced the run"),
            Column("branch", INDEXED_TEXT, True, "The branch or merge ref the run examined"),
            Column("commit_hash", "nvarchar(64)", True, "The commit the run examined"),
            Column(
                "kind", "nvarchar(64)", False, "The export's kind, such as traceability-summary"
            ),
            Column("part", "nvarchar(128)", False, "The test type or name the record gives"),
            Column("measure", "nvarchar(200)", False, "The field's path in the record"),
            Column("value", "float", True, "The field's value. A flag is 1 or 0"),
        ],
        ("repository", "build_id", "job_attempt", "kind", "part", "measure"),
    )


def pull_requests_table(schema: str) -> Table:
    """Return the fact of the pull requests, each with its review result and no person's name."""
    return fact_table(
        schema,
        "fact_pull_request",
        "One row per pull request: its target, its times, and its review result, with no"
        f" person's name. {FACTS_WRITER}",
        [
            Column("repository", INDEXED_TEXT, False, "The repository the pull request is in"),
            Column("pull_request_number", "int", False, "The pull request's number"),
            Column("target_branch", INDEXED_TEXT, True, "The branch it merges into"),
            Column("status", "nvarchar(32)", True, "active, completed, or abandoned"),
            Column("opened_at", "datetime2", True, "When it was opened, in UTC"),
            Column("completed_at", "datetime2", True, "When it was closed, in UTC"),
            Column(
                "review",
                "nvarchar(32)",
                True,
                "reviewed, self-approved, or no approval, as the peer review report reads it",
            ),
            Column("approvals", "int", True, "Approving votes from people other than its author"),
            Column("rejections", "int", True, "Rejecting votes"),
            Column("policy_bypassed", "bit", True, "1 where its completion bypassed policy"),
        ],
        ("repository", "pull_request_number"),
    )


def runs_table(schema: str) -> Table:
    """Return the fact of the ATC runs, one row for each run with its job status."""
    return fact_table(
        schema,
        "fact_atc_run",
        "One row per ATC run: its build, its branch and commit, and its job status."
        f" {FACTS_WRITER}",
        [
            Column("project", INDEXED_TEXT, True, "The project the pipeline is in"),
            Column("repository", INDEXED_TEXT, False, "The repository the run examined"),
            Column("build_id", "nvarchar(64)", False, "The build's id"),
            Column("job_attempt", "int", False, "The attempt of the job that produced the run"),
            Column("branch", INDEXED_TEXT, True, "The branch or merge ref the run examined"),
            Column("commit_hash", "nvarchar(64)", True, "The commit the run examined"),
            Column("job_status", "nvarchar(64)", True, "The job's status when ATC stored the run"),
            Column("stored_at", "datetime2", True, "When ATC stored the run's evidence, in UTC"),
        ],
        ("repository", "build_id", "job_attempt"),
    )


def tags_table(schema: str) -> Table:
    """Return the fact of the tags, which the release metrics read as releases."""
    return fact_table(
        schema,
        "fact_release",
        "One row per tag: its repository, its commit, and when it was made, with no person's"
        f" name. {FACTS_WRITER}",
        [
            Column("tag", "nvarchar(255)", False, "The tag's name"),
            Column("repository", INDEXED_TEXT, True, "The repository the tag is in"),
            Column("commit_hash", "nvarchar(64)", True, "The commit the tag names"),
            Column("tagged_at", "datetime2", True, "When the tag was made, in UTC"),
        ],
        ("tag",),
    )


def submissions_table(schema: str) -> Table:
    """Return the fact of the deliverables' submissions, with the customer's decisions."""
    return fact_table(
        schema,
        "fact_submission",
        "One row per submission of a deliverable: its due and submitted days and the customer's"
        f" decision. {FACTS_WRITER}",
        [
            Column("contract", "nvarchar(128)", False, "The contract, or empty"),
            Column("delivery_order", "nvarchar(128)", False, "The delivery order, or empty"),
            Column("deliverable", "nvarchar(64)", False, "The deliverable's number"),
            Column("document", "nvarchar(255)", True, "The document it delivers"),
            Column("revision", "nvarchar(32)", True, "The revision it delivers"),
            Column("due", "date", False, "The day it was due"),
            Column("submitted", "date", True, "The day it was submitted"),
            Column("decision", "nvarchar(64)", True, "The customer's decision"),
            Column("decided", "date", True, "The day of the decision"),
        ],
        ("contract", "delivery_order", "deliverable", "due"),
    )


def scans_table(schema: str) -> Table:
    """Return the fact of the releases' scan results, by tool and category."""
    return fact_table(
        schema,
        "fact_release_scan",
        f"One row per release, scan tool, and category: the count of findings. {FACTS_WRITER}",
        [
            Column("tag", "nvarchar(255)", False, "The release's tag"),
            Column("tool", "nvarchar(128)", False, "The scan tool"),
            Column("category", "nvarchar(64)", False, "The category or level of the findings"),
            Column("findings", "int", True, "The count of findings"),
            Column("scanned_on", "date", True, "The day of the scan"),
            Column("source", "nvarchar(32)", True, "sheet or sarif"),
        ],
        ("tag", "tool", "category"),
    )


def code_counts_table(schema: str) -> Table:
    """Return the fact of a line's lines of code at the commits the lead chooses."""
    return fact_table(
        schema,
        "fact_code_count",
        "One row per line, entry, class, and language: the files and lines at the entry's commit,"
        " and the change since the commit it is counted from. Written by cm status lines.",
        [
            Column("repository", "nvarchar(200)", False, "The line's repository"),
            Column("branch", "nvarchar(200)", False, "The line's branch"),
            Column("entry_kind", "nvarchar(16)", False, "month or release"),
            Column("entry_name", "nvarchar(64)", False, "The month, YYYY-MM, or the release's tag"),
            Column("release_name", "nvarchar(128)", True, "The release the work is toward, or is"),
            Column("commit_id", "char(40)", False, "The commit counted"),
            Column("from_commit", "char(40)", True, "The commit the change is counted from"),
            Column("class", "nvarchar(16)", False, "source or generated"),
            Column("language", "nvarchar(64)", False, "The language; Total on the source total"),
            Column("files", "int", False, "The files of the class and language at the commit"),
            Column("lines", "int", False, "Their physical lines"),
            Column("lines_added", "int", True, "Lines added since from_commit"),
            Column("lines_removed", "int", True, "Lines removed since from_commit"),
            Column("churn_added", "int", True, "With --churn, the merges' own lines added"),
            Column("churn_removed", "int", True, "With --churn, the merges' own lines removed"),
            Column("lines_modified", "int", True, "With --modified, the estimate of lines changed"),
            Column("counted_by", "nvarchar(256)", False, "The account that ran the count"),
            Column("counted_at", "datetime2", False, "When it ran, in UTC"),
        ],
        ("repository", "branch", "entry_kind", "entry_name", "class", "language"),
    )


def design_findings_table(schema: str) -> Table:
    """Return the fact of the releases' database design findings."""
    return fact_table(
        schema,
        "fact_design_finding",
        f"One row per database design finding of a release. {FACTS_WRITER}",
        [
            Column("tag", "nvarchar(255)", False, "The release's tag"),
            Column("database", "nvarchar(128)", True, "The database"),
            Column("source", "nvarchar(64)", True, "The check that found it"),
            Column("finding", "nvarchar(400)", False, "The finding's id"),
            Column("change", "nvarchar(255)", True, "The change that answers it, or empty"),
            Column("found_at", "datetime2", True, "When it was last found, in UTC"),
        ],
        ("tag", "finding"),
    )


def design_readings_table(schema: str) -> Table:
    """Return the fact of the releases' database design readings, one row per side read."""
    return fact_table(
        schema,
        "fact_design_reading",
        "One row per release, database, and side read: the count of objects and when."
        f" {FACTS_WRITER}",
        [
            Column("release", "nvarchar(255)", False, "The release whose design was read"),
            Column("database", "nvarchar(128)", False, "The database"),
            Column("side", "nvarchar(32)", False, "designed or delivered"),
            Column("objects", "int", True, "The count of objects read"),
            Column("read_at", "datetime2", True, "When it was last read, in UTC"),
        ],
        ("release", "database", "side"),
    )


def site_expected_table(schema: str) -> Table:
    """Return the fact of the release each site system is expected to run."""
    return fact_table(
        schema,
        "fact_site_expected",
        f"One row per site system: the release and updates it is expected to run. {FACTS_WRITER}",
        [
            Column("site", "nvarchar(255)", False, "The site's name as the sheet spells it"),
            Column("system", "nvarchar(255)", False, "The system's name as the sheet spells it"),
            Column("release", "nvarchar(255)", True, "The release expected"),
            Column("updates", "nvarchar(512)", True, "The updates expected, separated by ;"),
        ],
        ("site", "system"),
    )


def releases_table(schema: str) -> Table:
    """Return the fact of the earliest release that delivers each work item."""
    return fact_table(
        schema,
        "fact_work_item_release",
        "One row per work item a completed pull request links: the earliest release that holds"
        f" one of the commits its pull requests brought. {FACTS_WRITER}",
        [
            Column("work_item_number", "int", False, "The work item"),
            Column("tag", "nvarchar(255)", True, "The release's tag"),
            Column("repository", "nvarchar(255)", True, "The repository the tag is in"),
            Column("tagged_at", "datetime2", True, "When the tag was made, in UTC"),
        ],
        ("work_item_number",),
    )


def installs_table(schema: str) -> Table:
    """Return the fact of the installs the install reports state."""
    return fact_table(
        schema,
        "fact_install",
        f"One row per install at a site system, as an install report states it. {FACTS_WRITER}",
        [
            Column("install_number", "int", False, "The install's number in the kit's record"),
            Column("dim_site_key", "int", False, "The site, as it was on the install's day"),
            Column(
                "dim_site_system_key",
                "int",
                False,
                "The site system, as it was on the install's day",
            ),
            Column(
                "dim_product_version_key",
                "int",
                False,
                "The release installed, as it was on the install's day",
            ),
            Column("site", INDEXED_TEXT, True, "The site's name as the report spells it"),
            Column("site_system", INDEXED_TEXT, True, "The system's name as the report spells it"),
            Column("release", INDEXED_TEXT, True, "The release as the report spells it"),
            Column("updates", "nvarchar(max)", True, "The updates installed, separated by ;"),
            Column("media", INDEXED_TEXT, True, "The media the install used"),
            Column("installed_on", "date", True, "The day of the install"),
            Column("installed_by", INDEXED_TEXT, True, "Who installed it"),
            Column("case_name", INDEXED_TEXT, True, "The case the install was made under"),
        ],
        ("install_number",),
        ("dim_site", "dim_site_system", "dim_product_version"),
    )


def control_table(schema: str) -> Table:
    """Return the load control table, a row per loader, network, and workspace."""
    columns = (
        Column("load_control_key", "int IDENTITY(1,1)", False, "The row's key"),
        Column("loader", "nvarchar(64)", False, "The loader this row is for"),
        Column("network", "nvarchar(16)", True, "The network the loader ran on"),
        Column("workspace", "nvarchar(64)", True, "The workspace the loader ran in"),
        Column("last_run", "datetime2", True, "When the loader last ran to its end, in UTC"),
        Column("watermark", INDEXED_TEXT, True, "How far the loader has read"),
        Column("message", "nvarchar(max)", True, "What the last run reported"),
    )
    return Table(
        schema,
        "load_control",
        "control",
        "One row per loader, with its last run. "
        "Written by cm warehouse dimensions and cm warehouse facts.",
        columns,
        ("pk_load_control", ("load_control_key",)),
        (
            Index(
                "ux_load_control__loader_network_workspace",
                ("loader", "network", "workspace"),
                True,
            ),
        ),
        replaces=("ux_load_control__loader", "ux_load_control__loader_network"),
    )


@dataclass
class Plan:
    """The warehouse's tables, the dimensions they are planned from, and the CM tables lacking."""

    tables: list[Table] = field(default_factory=list)
    dimensions: list[Dimension] = field(default_factory=list)
    from_export: list[Dimension] = field(default_factory=list)
    lacking: list[str] = field(default_factory=list)

    @property
    def ready(self) -> bool:
        """Return whether every CM table the dimensions read is there."""
        return not self.lacking


def plan(cm: Listing, schema: str) -> Plan:
    """Return the warehouse's tables, planned from the CM tables' catalog."""
    found = Plan()
    found.lacking = [
        f"{table}: the CM tables have no {source}"
        for table, source in DIMENSIONS
        if source not in cm.tables
    ]
    found.dimensions = [
        Dimension(table, source, attributes_of(cm, source))
        for table, source in DIMENSIONS
        if source in cm.tables
    ]
    found.tables = [dimension_table(cm, d, schema) for d in found.dimensions]
    found.from_export = [dimension for dimension, _, _ in FROM_EXPORT]
    found.tables += [export_dimension_table(d, said, a, schema) for d, said, a in FROM_EXPORT]
    found.tables += [
        transitions_table(schema),
        revisions_table(schema),
        installs_table(schema),
        releases_table(schema),
        objectives_table(schema),
        measures_table(schema),
        pull_requests_table(schema),
        runs_table(schema),
        tags_table(schema),
        submissions_table(schema),
        scans_table(schema),
        design_findings_table(schema),
        design_readings_table(schema),
        code_counts_table(schema),
        site_expected_table(schema),
        control_table(schema),
    ]
    return found
