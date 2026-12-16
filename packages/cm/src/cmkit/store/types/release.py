"""The record types the release module owns."""

from cmkit.store.types.model import Field, RecordType

TYPES: tuple[RecordType, ...] = (
    RecordType(
        name="release_audit",
        description="One audit of a release from its tag, with its result and when it ran.",
        loader="release",
        key=("id",),
        fields=(
            Field("id", "integer", "The run's number, assigned by the store. The key."),
            Field("tag", "text", "The release's tag."),
            Field(
                "since_tag",
                "text",
                "The tag of the release it was compared with. NULL for the repository's first"
                " release.",
            ),
            Field("ran_at", "text", "When the audit ran."),
            Field("commits", "integer", "The count of commits the release adds."),
            Field(
                "flagged",
                "integer",
                "The count of added commits whose status does not pass.",
            ),
            Field(
                "off_branch",
                "integer",
                "The count of added commits not on the integration branch of the tag's repository.",
            ),
            Field("result", "text", "pass or fail."),
            Field("evidence", "text", "The evidence file, relative to the workspace folder."),
            Field("repository", "text", "The repository the tag is in."),
        ),
    ),
    RecordType(
        name="release_media",
        description="One file of a release's media, with its hash when the media was recorded.",
        loader="release",
        key=("tag", "path"),
        fields=(
            Field("tag", "text", "The release's tag. With `path`, the key."),
            Field("path", "text", "The file's path under the media folder."),
            Field("size", "integer", "The file's size in bytes."),
            Field("sha256", "text", "The file's SHA-256."),
            Field("recorded_at", "text", "When the media was recorded."),
        ),
    ),
    RecordType(
        name="release_scan",
        description="The count of findings one scan tool reported in one category for a release.",
        loader="release",
        key=("tag", "tool", "category"),
        fields=(
            Field("tag", "text", "The release's tag."),
            Field("tool", "text", "The scan tool."),
            Field("category", "text", "The category of the findings, in your own words."),
            Field("findings", "integer", "The count of findings."),
            Field("scanned_on", "text", "The day of the scan."),
            Field(
                "source",
                "text",
                "`sarif` for a row counted from a SARIF file, where the category is a level."
                " `sheet` for a row of the scans sheet. A NULL reads as `sheet`.",
            ),
        ),
    ),
    RecordType(
        name="release_decision",
        kind="decision",
        description="One decision a named person made about a release.",
        loader="release",
        key=("tag", "kind"),
        fields=(
            Field("tag", "text", "The release's tag. With `kind`, the key."),
            Field("kind", "text", "promotion, scan exception, or baseline confirmed."),
            Field("decided_by", "text", "Who decided."),
            Field("text", "text", "The decision, or where the exception is written down."),
            Field("decided_at", "text", "When it was recorded."),
            Field(
                "commit_id",
                "text",
                "For a baseline confirmed, the commit the tag named when it was confirmed.",
            ),
            Field("decided_account", "text", "The signed-in account that recorded the decision."),
        ),
    ),
    RecordType(
        name="design_object",
        description="One object of a database's design, as a reading of the catalog found it.",
        loader="release",
        key=("database", "side", "release", "object_type", "parent_object", "object_name"),
        fields=(
            Field(
                "database",
                "text",
                "The name the settings file's designs section gives the database.",
            ),
            Field("side", "text", "designed or delivered."),
            Field("release", "text", "The release's tag the reading is for."),
            Field("object_type", "text", "table, column, key, function, or stored procedure."),
            Field(
                "parent_object",
                "text",
                "The table a column or a key is in. NULL for the other objects.",
            ),
            Field("object_name", "text", "The name, with its schema where it is not `dbo`."),
            Field("data_type", "text", "A column's declared type. NULL for the other objects."),
            Field("read_at", "text", "When the reading was taken."),
        ),
    ),
    RecordType(
        name="design_finding",
        description="One finding of a release's database design audit or design check.",
        loader="release",
        key=("tag", "finding"),
        fields=(
            Field("tag", "text", "The release's tag. With `finding`, the key."),
            Field("database", "text", "The name the settings file's designs section gives it."),
            Field("source", "text", "audit or check, the command that found it."),
            Field("finding", "text", "The finding's id, which the findings list prints."),
            Field(
                "detail",
                "text",
                "What was found, such as `not requested` or `the two types differ`.",
            ),
            Field(
                "change",
                "text",
                "Each change whose request is not shown, with commas. NULL when each change shows"
                " its"
                " request.",
            ),
            Field("found_at", "text", "When the command found it."),
        ),
    ),
    RecordType(
        name="problem_declaration",
        kind="decision",
        description=(
            "The problems a release declared it ships with: its day and the count. A declaration"
            " made again is a row of its own, and the row it replaces stays, marked withdrawn."
        ),
        loader="release",
        key=("tag", "number"),
        fields=(
            Field("tag", "text", "The release's tag. With `number`, the key."),
            Field("declared_on", "text", "The release's day, in UTC."),
            Field("source", "text", "baseline confirmed or tagged: where the day came from."),
            Field("recorded_at", "text", "When the declaration was recorded."),
            Field("problems", "integer", "The count of problems declared."),
            Field("number", "integer", "The declaration's number for the release, from 1."),
            Field(
                "area",
                "text",
                "The area path the declaration was made for. NULL where the command's `--area` and"
                " the settings file's area line for the tag's repository are both left out.",
            ),
            Field("withdrawn_by", "text", "Who declared the release's problems again."),
            Field("withdrawn_at", "text", "When the declaration made again took its place."),
            Field("withdrawn_reason", "text", "Why the problems were declared again."),
            Field(
                "withdrawn_account",
                "text",
                "The signed-in account that declared the problems again.",
            ),
        ),
    ),
    RecordType(
        name="declared_problem",
        kind="bookkeeping",
        description="One problem a release declared, with its state on the release's day.",
        loader="release",
        key=("tag", "declaration", "work_item_id"),
        fields=(
            Field(
                "tag", "text", "The release's tag. With `declaration` and `work_item_id`, the key."
            ),
            Field("work_item_id", "integer", "The problem's work item."),
            Field("type", "text", "The work item's type."),
            Field("title", "text", "Its title on the release's day."),
            Field("state", "text", "Its state on the release's day."),
            Field("category", "text", "DR for a discrepancy report, NULL for a defect."),
            Field("declaration", "integer", "The number of the declaration that lists it."),
        ),
    ),
    RecordType(
        name="release_value",
        kind="copy",
        description="One value of a release's Software Version Description, from the CMDB.",
        loader="release",
        key=("tag", "part", "name"),
        fields=(
            Field("tag", "text", "The release's tag. With `part` and `name`, the key."),
            Field("part", "text", "field, component, document, or supplied."),
            Field(
                "name",
                "text",
                "A field's name, a component's or supplied product's name, or a document's number.",
            ),
            Field(
                "value",
                "text",
                "A field's value, a supplied product's version, or a document's revision.",
            ),
            Field("detail", "text", "A document's type and title, or a supplied product's origin."),
            Field("record", "text", "The CMDB type and attribute the value came from."),
            Field("loaded_at", "text", "When the sheet was loaded."),
        ),
    ),
    RecordType(
        name="release_sbom",
        description="A release's software bill of materials, as the pipeline wrote it.",
        loader="release",
        key=("tag",),
        fields=(
            Field("tag", "text", "The release's tag, the key."),
            Field("source", "text", "The file, or the build and artifact, it was read from."),
            Field("sha256", "text", "The file's SHA-256."),
            Field("form", "text", "The file's format, SPDX."),
            Field("version", "text", "The format's version, 2.2 or 2.3."),
            Field("created", "text", "When the tool wrote it, as the file states."),
            Field("creators", "text", "The organization and the tool that wrote it."),
            Field("recorded_at", "text", "When it was recorded."),
        ),
    ),
    RecordType(
        name="release_package",
        description="One package a release's bill of materials lists.",
        loader="release",
        key=("tag", "name", "version"),
        fields=(
            Field("tag", "text", "The release's tag. With `name` and `version`, the key."),
            Field("name", "text", "The package's name."),
            Field("version", "text", "The package's version."),
            Field("supplier", "text", "Who supplied it, where the file states it."),
            Field("license", "text", "Its license, where the file states it."),
            Field("purl", "text", "Its package URL, where the file states it."),
            Field("described", "integer", "1 for the package the document describes, the release."),
        ),
    ),
    RecordType(
        name="release_sbom_file",
        description="One file a release's bill of materials lists, with its hash.",
        loader="release",
        key=("tag", "path"),
        fields=(
            Field("tag", "text", "The release's tag. With `path`, the key."),
            Field("path", "text", "The file's path under the build's output."),
            Field("sha256", "text", "The file's SHA-256, as the bill of materials states it."),
        ),
    ),
    RecordType(
        name="release_advisory",
        description="One security advisory a release's bill of materials gives for a package.",
        loader="release",
        key=("tag", "package", "version", "identifier"),
        fields=(
            Field("tag", "text", "The release's tag. With the package and identifier, the key."),
            Field("package", "text", "The package's name."),
            Field("version", "text", "The package's version."),
            Field("identifier", "text", "The advisory's identifier, such as a GHSA identifier."),
            Field("severity", "text", "Its severity, or unknown when the file leaves it out."),
            Field("summary", "text", "Its summary."),
        ),
    ),
)
