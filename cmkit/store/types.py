"""The record type definitions, as data."""

import json
from dataclasses import asdict, dataclass

ACRONYMS = ("atc", "sbom")


@dataclass(frozen=True)
class Field:
    """One field of a record type."""

    name: str
    type: str
    description: str


@dataclass(frozen=True)
class RecordType:
    """One record type: its fields, its key, its loader, and whether an export writes it unasked."""

    name: str
    description: str
    loader: str
    key: tuple[str, ...]
    fields: tuple[Field, ...]
    exported: bool = True
    # fact: read from a system or made by the kit's own runs; decision: a record a person makes;
    # copy: a copy of a record the CMDB keeps; bookkeeping: the kit's own, or worked out from rows
    kind: str = "fact"

    @property
    def module(self) -> str:
        """Return the module that owns the record: the one whose loader writes it."""
        return OWNERS[self.loader]


OWNERS = {
    "work-items": "record",
    "code": "record",
    "every": "record",
    "items": "record",
    "tags": "record",
    "files": "record",
    "objectives": "record",
    "people": "record",
    "intake": "intake",
    "pipeline": "pipeline",
    "collect": "pipeline",
    "release": "release",
    "install": "install",
    "document": "document",
    "transfer": "transfer",
    "excerpt": "excerpt",
    "service": "service",
    "governance": "governance",
}


RECORD_TYPES: tuple[RecordType, ...] = (
    RecordType(
        name="work_item",
        description=(
            "One revision of a work item on the work tracking server, as the server records it."
        ),
        loader="work-items",
        key=("id", "rev"),
        fields=(
            Field("id", "integer", "The work item's id on the server."),
            Field("rev", "integer", "The revision number. With `id`, the key."),
            Field("type", "text", "The work item type, such as Feature, Bug, or User Story."),
            Field("title", "text", "The title as of this revision."),
            Field("state", "text", "The state as of this revision."),
            Field("parent_id", "integer", "The parent's id at this revision, if any."),
            Field("created", "text", "When the work item was created."),
            Field("changed", "text", "When this revision was made."),
            Field("iteration_path", "text", "The iteration path as of this revision."),
            Field("area_path", "text", "The area path as of this revision, which names the team."),
            Field(
                "story_points",
                "real",
                "The story points as of this revision, where the type has the field.",
            ),
            Field(
                "severity",
                "text",
                "The severity as of this revision, where the type has the field.",
            ),
            Field(
                "state_category",
                "text",
                "The category of the revision's state, such as Proposed or Completed.",
            ),
            Field(
                "planned_increment",
                "text",
                "The increment the field `planned_increment_field` names, at this revision.",
            ),
            Field(
                "change_type",
                "text",
                "The change request type, from the field `intake.fields` maps `category_field` to,"
                " as of this revision.",
            ),
            Field(
                "cause", "text", "The cause, from the field `cause_field` names, at this revision."
            ),
            Field(
                "board_priority",
                "text",
                "The board's priority, from the field `board_priority_field` names.",
            ),
            Field(
                "found_in_release",
                "text",
                "The release it was found in, from the field `found_in_release_field` names.",
            ),
            Field(
                "duplicate_of",
                "integer",
                "The work item its Duplicate Of link names at this revision, if any.",
            ),
        ),
    ),
    RecordType(
        name="work_item_state",
        description=(
            "One change of a work item's state, with who made it and when."
            " The approval of a change is one of these."
        ),
        loader="work-items",
        key=("work_item_id", "rev"),
        fields=(
            Field("work_item_id", "integer", "The work item's id."),
            Field(
                "rev",
                "integer",
                "The revision in which the state changed. It and `work_item_id` are the key.",
            ),
            Field("state", "text", "The state the item moved to."),
            Field(
                "changed_by",
                "text",
                "The display name of the person who moved it, as the server gave it at the time.",
            ),
            Field("changed_at", "text", "When they moved it."),
            Field(
                "changed_account",
                "text",
                "The account of the person who moved it, as the server names it, such as"
                " `DOMAIN\\user`. A rename of the account leaves it unchanged. Blank on a row"
                " an earlier kit loaded.",
            ),
        ),
    ),
    RecordType(
        name="change_request",
        description="One customer change request, keyed by its number.",
        loader="intake",
        key=("number",),
        fields=(
            Field("number", "text", "The change request's number, from the export. The key."),
            Field("title", "text", "The title from the export's title line."),
            Field("type", "text", "The change request type from the export."),
            Field("reference", "text", "The requirement the change request names as its parent."),
            Field("source_key", "text", "The tracker's key for the document."),
            Field(
                "feature_id", "integer", "The Feature's id on the server, once created or found."
            ),
            Field("converted", "text", "When the conversion last recorded it."),
            Field("fields", "text", "The mapped export fields and their values, as JSON."),
            Field(
                "category",
                "text",
                "ER or DR, from the CR Type and the settings file's intake.categories section."
                " NULL where the settings file leaves the section out.",
            ),
            Field("description", "text", "The text of the export's Description section."),
            Field(
                "requirement_id",
                "text",
                "The id ATC's converter gives the change request's requirement: its Formal Number,"
                " or the tracker's key where the change request's Formal Number is blank.",
            ),
            Field(
                "repository",
                "text",
                "The repository the change request is work on, from the conversion. NULL where"
                " the conversion leaves it out.",
            ),
        ),
    ),
    RecordType(
        name="commit",
        description=(
            "One commit on a repository's integration branch, as the version control system"
            " records it."
        ),
        loader="code",
        key=("repository", "id"),
        fields=(
            Field("id", "text", "The commit's SHA-1. With the repository, the key."),
            Field("repository", "text", "The repository's name. With the id, the key."),
            Field("branch", "text", "The branch the commit was listed on."),
            Field("author", "text", "The author's name."),
            Field("author_date", "text", "When it was authored."),
            Field("committer", "text", "The committer's name."),
            Field("committer_date", "text", "When it was committed."),
            Field("parents", "text", "The parent commit ids, comma separated."),
            Field(
                "message", "text", "The commit's message, for a person. The rule does not read it."
            ),
        ),
    ),
    RecordType(
        name="managed_repository",
        description=(
            "A repository the app's settings list, with its project and integration branch, as"
            " the newest code load read them. A report reads a record's project through it."
        ),
        loader="code",
        key=("name",),
        fields=(
            Field("name", "text", "The repository's name, as the settings spell it. The key."),
            Field("project", "text", "The project the repository is in on the server."),
            Field("integration_branch", "text", "The repository's integration branch."),
            Field("loaded_at", "text", "When the code load read it."),
        ),
    ),
    RecordType(
        name="pull_request",
        description=(
            "One pull request into a repository's integration branch, one of its release"
            " branches, or, with the protected load, one of its protected branches, with its"
            " status and completion."
        ),
        loader="code",
        key=("id",),
        fields=(
            Field("id", "integer", "The pull request's id. The key."),
            Field("repository", "text", "The repository's name."),
            Field("status", "text", "active, completed, or abandoned."),
            Field("title", "text", "The title, for a person. The rule does not read it."),
            Field("source_branch", "text", "The source branch name."),
            Field("target_branch", "text", "The target branch name."),
            Field("created_by", "text", "Who made it."),
            Field("created_at", "text", "When it was made."),
            Field("closed_by", "text", "Who completed or abandoned it."),
            Field("closed_at", "text", "When it was closed."),
            Field("merge_commit", "text", "The commit the completion made on the target branch."),
            Field("source_commit", "text", "The source branch's commit at completion."),
            Field("bypass_policy", "integer", "1 when the completion bypassed policy."),
            Field("merge_strategy", "text", "The completion's merge strategy."),
            Field("last_push_at", "text", "When the source branch was last pushed."),
            Field(
                "dod_checked",
                "integer",
                "The checked task items of the description's definition of done. NULL where the"
                " description lists zero task items.",
            ),
            Field(
                "dod_open",
                "integer",
                "The open task items of the description's definition of done. NULL where the"
                " description lists zero task items.",
            ),
            Field(
                "dod_unit_test",
                "integer",
                "1 when a checked item names the unit test evidence, 0 when the checked items"
                " leave it"
                " out. NULL where the description lists zero task items.",
            ),
        ),
    ),
    RecordType(
        name="pull_request_work_item",
        description="One link from a pull request to a work item.",
        loader="code",
        key=("pull_request_id", "work_item_id"),
        fields=(
            Field("pull_request_id", "integer", "The pull request. With `work_item_id`, the key."),
            Field("work_item_id", "integer", "The linked work item."),
        ),
    ),
    RecordType(
        name="pull_request_vote",
        description="One reviewer's vote on a pull request.",
        loader="code",
        key=("pull_request_id", "reviewer"),
        fields=(
            Field("pull_request_id", "integer", "The pull request. With `reviewer`, the key."),
            Field("reviewer", "text", "The reviewer's display name."),
            Field(
                "vote",
                "integer",
                "10 approved, 5 approved with suggestions, 0 no vote, -5 waiting, -10 rejected.",
            ),
            Field("required", "integer", "1 when the reviewer was required."),
            Field(
                "voted_at",
                "text",
                "When the reviewer last voted. NULL where the server leaves the time out.",
            ),
            Field("voted_for", "text", "The groups the vote counted for, separated by `;`."),
        ),
    ),
    RecordType(
        name="pull_request_commit",
        description="One commit a pull request brought.",
        loader="code",
        key=("pull_request_id", "commit_id"),
        fields=(
            Field("pull_request_id", "integer", "The pull request. With `commit_id`, the key."),
            Field("commit_id", "text", "A commit the pull request brought."),
        ),
    ),
    RecordType(
        name="gate_run",
        description="One run of the gate on the commit a build is made from, and when.",
        loader="pipeline",
        key=("id",),
        fields=(
            Field("id", "integer", "The run's number, assigned by the store. The key."),
            Field("commit_id", "text", "The commit judged."),
            Field(
                "status",
                "text",
                "The rule's status for it, then the count of flagged commits beneath it, when any.",
            ),
            Field("pull_request_id", "integer", "The pull request the rule chose, when any."),
            Field("change_id", "integer", "The change the rule found, when any."),
            Field("ran_at", "text", "When the gate ran."),
            Field("evidence", "text", "The evidence file, relative to the workspace folder."),
            Field("repository", "text", "The repository the commit was judged in."),
        ),
    ),
    RecordType(
        name="tag",
        description=(
            "One tag the tag load read from a repository, with the commit it marks. A release is a"
            " tag."
        ),
        loader="tags",
        key=("name",),
        fields=(
            Field("name", "text", "The tag's name after `refs/tags/`. The key."),
            Field("repository", "text", "The repository's name."),
            Field("commit_id", "text", "The commit the tag marks."),
            Field("annotated", "integer", "1 for an annotated tag, 0 for a lightweight one."),
            Field("tagged_by", "text", "Who made the tag."),
            Field(
                "tagged_at",
                "text",
                "When an annotated tag was made, or when a lightweight tag's commit was committed.",
            ),
            Field("message", "text", "An annotated tag's message."),
            Field(
                "first_loaded_at",
                "text",
                "When the tag load first read the tag, in UTC. Empty for a tag read in its"
                " repository's first tag load.",
            ),
        ),
    ),
    RecordType(
        name="tag_commit",
        description=(
            "One commit a tag reaches. It is the tagged commit, or a commit before it in history."
        ),
        loader="tags",
        key=("tag", "commit_id"),
        fields=(
            Field("tag", "text", "The tag's name. With `commit_id`, the key."),
            Field("commit_id", "text", "A commit the tag reaches."),
        ),
    ),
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
        name="site_expected",
        kind="copy",
        description="What one site system should run. It names the release and the updates.",
        loader="install",
        key=("site_key", "system_key"),
        fields=(
            Field("site_key", "text", "The site's name in lower case. With `system_key`, the key."),
            Field("system_key", "text", "The system's name in lower case."),
            Field("site", "text", "The site's name as the sheet spells it."),
            Field("system", "text", "The system's name as the sheet spells it."),
            Field("release", "text", "The release the system should run."),
            Field(
                "updates", "text", "The updates the system should have, separated by semicolons."
            ),
            Field("loaded_at", "text", "When the row was last written."),
        ),
    ),
    RecordType(
        name="install",
        description="One install at a site system, as the install report states it.",
        loader="install",
        key=("id",),
        fields=(
            Field("id", "integer", "The row's number, assigned by the store. The key."),
            Field("site_key", "text", "The site's name in lower case."),
            Field("system_key", "text", "The system's name in lower case."),
            Field("site", "text", "The site's name as the report spells it."),
            Field("system", "text", "The system's name as the report spells it."),
            Field("release", "text", "The release installed."),
            Field("updates", "text", "The updates installed, separated by semicolons."),
            Field("media", "text", "The media the install used."),
            Field("date", "text", "The day of the install, as year, month, day."),
            Field("installed_by", "text", "Who installed it."),
            Field(
                "case_name",
                "text",
                "The case the install was made under, when the report names one.",
            ),
            Field("loaded_at", "text", "When the row was written."),
        ),
    ),
    RecordType(
        name="document_revision",
        kind="copy",
        description="One approved revision of a controlled document, with a checksum of its file.",
        loader="document",
        key=("document_key", "revision"),
        fields=(
            Field("document_key", "text", "The document's identifier in lower case."),
            Field("document", "text", "The document's identifier as the sheet spells it."),
            Field("title", "text", "The document's title."),
            Field("revision", "text", "The revision. With `document_key`, the key."),
            Field("approved_on", "text", "The day the revision was approved."),
            Field("approved_by", "text", "Who approved it."),
            Field("file", "text", "The path of the revision's file in the library."),
            Field("sha256", "text", "The SHA-256 checksum of the file when it was registered."),
            Field("registered_at", "text", "When the row was written."),
        ),
    ),
    RecordType(
        name="document_review",
        description="One review of a document revision by one reviewer, with its comment counts.",
        loader="document",
        key=("id",),
        fields=(
            Field("id", "integer", "The row's number, assigned by the store. The key."),
            Field("document_key", "text", "The document's identifier in lower case."),
            Field("document", "text", "The document's identifier as the sheet spells it."),
            Field("revision", "text", "The revision reviewed."),
            Field("reviewer", "text", "The reviewer."),
            Field("reviewed_on", "text", "The day of the review."),
            Field("comments", "integer", "The count of comments the reviewer made."),
            Field(
                "open", "integer", "The count of those comments still waiting for a disposition."
            ),
            Field("loaded_at", "text", "When the row was written."),
        ),
    ),
    RecordType(
        name="submission",
        description="One deliverable due, with the document revision delivered and its submission.",
        loader="document",
        key=("contract_key", "delivery_order_key", "deliverable_key", "due"),
        fields=(
            Field("deliverable_key", "text", "The deliverable's identifier in lower case."),
            Field("deliverable", "text", "The deliverable's identifier as the sheet spells it."),
            Field("document_key", "text", "The document's identifier in lower case."),
            Field("document", "text", "The document delivered."),
            Field("revision", "text", "The revision delivered."),
            Field(
                "due",
                "text",
                "The day the deliverable is due. With `contract_key`, `delivery_order_key`, and"
                " `deliverable_key`, the key.",
            ),
            Field("submitted", "text", "The day it was submitted, blank until then."),
            Field("letter", "text", "The letter it was submitted under."),
            Field("tracking", "text", "The tracking number of the submission."),
            Field(
                "decision_letter",
                "text",
                "The customer's letter that gives the decision, blank until it comes.",
            ),
            Field("loaded_at", "text", "When the row was written."),
            Field(
                "decision",
                "text",
                "The government's decision. It is approved, approved with comments, or"
                " disapproved.",
            ),
            Field("decided", "text", "The day of the decision, blank until then."),
            Field("contract_key", "text", "The contract number in lower case."),
            Field(
                "contract",
                "text",
                "The contract it is delivered under, as the CDRL list spells it where one is"
                " loaded, else as the sheet does.",
            ),
            Field("delivery_order_key", "text", "The delivery order's number in lower case."),
            Field("delivery_order", "text", "The delivery order, spelled as `contract` is."),
        ),
    ),
    RecordType(
        name="contract_deliverable",
        kind="copy",
        description=(
            "One item of the contract data requirements list, from the CMDB module's exchange."
        ),
        loader="document",
        key=("contract_key", "delivery_order_key", "cdrl_key"),
        fields=(
            Field(
                "contract_key",
                "text",
                "The contract number in lower case. With `delivery_order_key` and `cdrl_key`,"
                " the key.",
            ),
            Field("delivery_order_key", "text", "The delivery order's number in lower case."),
            Field("cdrl_key", "text", "The CDRL's number in lower case."),
            Field("cdrl", "text", "The CDRL's number as the sheet spells it, such as A001."),
            Field("title", "text", "The deliverable's title."),
            Field("did", "text", "The data item description it is prepared to."),
            Field("contract", "text", "The contract number."),
            Field("delivery_order", "text", "The delivery order under the contract."),
            Field("direction", "text", "Whether the deliverable is owed or received."),
            Field("loaded_at", "text", "When the row was written."),
            Field("clin", "text", "The contract line item the deliverable is priced under."),
            Field("charge_code", "text", "The charge code its work is charged to."),
            Field("did_revision", "text", "The revision of the data item description."),
        ),
    ),
    RecordType(
        name="transfer",
        kind="decision",
        description="One transfer of a batch of items between networks, from request to arrival.",
        loader="transfer",
        key=("reference",),
        fields=(
            Field(
                "reference", "text", "The sending network's name, a dash, and a number. The key."
            ),
            Field("network", "text", "The network the transfer was requested on."),
            Field("direction", "text", "The direction, as the requester stated it."),
            Field("requester", "text", "Who asked for the transfer."),
            Field("reviewer", "text", "Who read the material before it crossed."),
            Field("media", "text", "The media the items moved on."),
            Field("classification", "text", "The classification of the batch."),
            Field("requested_at", "text", "When the transfer was requested."),
            Field("agent", "text", "The data transfer agent who approved the batch."),
            Field("approved_at", "text", "When the batch was approved."),
            Field("received_at", "text", "When the items were checked on arrival."),
            Field("state", "text", "requested, approved, or received."),
            Field("result", "text", "intact or differs, once the items are checked on arrival."),
            Field("manifest", "text", "The path of the manifest file this store read or wrote."),
            Field("received_by", "text", "Who checked the items on arrival."),
            Field(
                "requested_account",
                "text",
                "The signed-in account that requested the transfer.",
            ),
            Field("approved_account", "text", "The signed-in account that approved the batch."),
            Field(
                "received_account",
                "text",
                "The signed-in account that checked the items on arrival.",
            ),
        ),
    ),
    RecordType(
        name="transfer_item",
        kind="decision",
        description="One item of a transfer, with its hash before and after it crossed.",
        loader="transfer",
        key=("reference", "path"),
        fields=(
            Field("reference", "text", "The transfer. With `path`, the key."),
            Field("path", "text", "The item's path under the transfer's folder."),
            Field("size", "integer", "The item's size in bytes when it was listed."),
            Field("sha256", "text", "The item's SHA-256 before it crossed."),
            Field("arrived_sha256", "text", "The item's SHA-256 on arrival."),
            Field("result", "text", "intact, altered, missing, or not listed."),
        ),
    ),
    RecordType(
        name="commit_file",
        description="One file a commit changed, as the server lists the commit's changes.",
        loader="files",
        key=("commit_id", "path"),
        fields=(
            Field("commit_id", "text", "The commit. With `path`, the key."),
            Field(
                "path",
                "text",
                "The file's path from the repository's top folder, such as `src/app.py`.",
            ),
            Field("change", "text", "The kind of change, such as add, edit, or delete."),
            Field(
                "lines_added",
                "integer",
                "The lines the commit added to the file, from the clone. NULL for a binary file"
                " and for a commit not counted.",
            ),
            Field(
                "lines_removed",
                "integer",
                "The lines the commit removed from the file, the same way.",
            ),
        ),
    ),
    RecordType(
        name="commit_scan",
        description="One commit whose changed files have been read from the server.",
        loader="files",
        key=("commit_id",),
        fields=(
            Field("commit_id", "text", "The commit. The key."),
            Field("files", "integer", "The count of files the commit changed."),
            Field("scanned_at", "text", "When its files were read."),
            Field(
                "counted",
                "integer",
                "1 where the load read the commit's line counts from the clone.",
            ),
        ),
    ),
    RecordType(
        name="component_map",
        description=(
            "One line of the file to component map. It names a path pattern and its component."
        ),
        loader="excerpt",
        key=("position",),
        fields=(
            Field("position", "integer", "The line's place in the sheet. The key."),
            Field("pattern", "text", "The path pattern, with * for any run of characters."),
            Field("component", "text", "The component the files that fit belong to."),
            Field(
                "repository",
                "text",
                "The repository whose files the line fits. Blank for a line that fits each one.",
            ),
        ),
    ),
    RecordType(
        name="interface",
        kind="copy",
        description="One interface of the product, with the component on each side.",
        loader="excerpt",
        key=("name",),
        fields=(
            Field("name", "text", "The interface's name. The key."),
            Field("side_a", "text", "The component on one side."),
            Field("side_b", "text", "The component on the other side."),
        ),
    ),
    RecordType(
        name="excerpt_mark",
        kind="decision",
        description="One component marked as not affected by a change, with the reason.",
        loader="excerpt",
        key=("change_id", "component"),
        fields=(
            Field("change_id", "integer", "The change. With `component`, the key."),
            Field("component", "text", "The component marked."),
            Field("reason", "text", "Why the change does not affect it."),
            Field("marked_by", "text", "Who marked it."),
            Field("marked_at", "text", "When it was marked."),
            Field("marked_account", "text", "The signed-in account that marked it."),
        ),
    ),
    RecordType(
        name="excerpt",
        description="One component list produced for a change, with its counts and its file.",
        loader="excerpt",
        key=("id",),
        fields=(
            Field("id", "integer", "The row's number, assigned by the store. The key."),
            Field("change_id", "integer", "The change the list is for."),
            Field("produced_at", "text", "When the list was produced."),
            Field("components", "integer", "The count of components written to the file."),
            Field("interfaces", "integer", "The count of interfaces written to the file."),
            Field("unmapped", "integer", "The count of files outside every pattern."),
            Field("file", "text", "The file of names, relative to the workspace folder."),
        ),
    ),
    RecordType(
        name="work_item_field",
        description="The current value of a field the settings file has the work item load read.",
        loader="work-items",
        key=("work_item_id", "field"),
        fields=(
            Field("work_item_id", "integer", "The work item. With `field`, the key."),
            Field("field", "text", "The field's reference name on the server."),
            Field("value", "text", "The field's value at the last load."),
            Field("rev", "integer", "The work item's revision at the last load."),
        ),
    ),
    RecordType(
        name="service",
        kind="copy",
        description="One shared service, with its owner, its support end, and what it depends on.",
        loader="service",
        key=("service_key",),
        fields=(
            Field("service_key", "text", "The service's name in lower case. The key."),
            Field("name", "text", "The service's name as the sheet spells it."),
            Field("owner", "text", "Who keeps the service."),
            Field("host", "text", "Where it runs."),
            Field("version", "text", "Its version."),
            Field("support_end", "text", "The day its support ends, when the sheet gives one."),
            Field("depends_on", "text", "The services it depends on, separated by semicolons."),
            Field("criticality", "text", "Its criticality, in your own words."),
            Field("loaded_at", "text", "When the row was last written."),
        ),
    ),
    RecordType(
        name="finding",
        kind="decision",
        description="What a person decided about one commit a release audit flags.",
        loader="governance",
        key=("tag", "commit_id"),
        fields=(
            Field("tag", "text", "The release's tag. With `commit_id`, the key."),
            Field(
                "commit_id",
                "text",
                "The commit the audit flags, or a design finding's id, such as"
                " `Planner/audit/added/column/Orders.Region`.",
            ),
            Field("owner", "text", "Who owns the finding."),
            Field("due", "text", "The day the finding is due to be settled."),
            Field("accepted_by", "text", "Who accepted the finding, when it is accepted."),
            Field("accepted_at", "text", "When it was accepted."),
            Field("reason", "text", "Why it was accepted."),
            Field("updated_at", "text", "When the row was last written."),
            Field(
                "assigned_account",
                "text",
                "The signed-in account that gave the finding its owner.",
            ),
            Field("accepted_account", "text", "The signed-in account that accepted the finding."),
        ),
    ),
    RecordType(
        name="receipt",
        kind="decision",
        description="One receipt of software from another organization into the library.",
        loader="transfer",
        key=("reference",),
        fields=(
            Field("reference", "text", "The network's name, a dash, R, and a number. The key."),
            Field("sender", "text", "Who sent the software."),
            Field("received_by", "text", "Who received it."),
            Field(
                "accepted_against", "text", "What it was accepted against, such as an agreement."
            ),
            Field("checks", "text", "The intake checks made, separated by semicolons."),
            Field("exception", "text", "An exception to the checks, when one was made."),
            Field("authorized_by", "text", "Who authorized the exception."),
            Field("received_at", "text", "When the receipt was recorded."),
            Field("received_account", "text", "The signed-in account that recorded the receipt."),
        ),
    ),
    RecordType(
        name="receipt_item",
        kind="decision",
        description="One file of a receipt, with its hash when it was received.",
        loader="transfer",
        key=("reference", "path"),
        fields=(
            Field("reference", "text", "The receipt. With `path`, the key."),
            Field("path", "text", "The file's path under the received folder."),
            Field("size", "integer", "The file's size in bytes."),
            Field("sha256", "text", "The file's SHA-256 when it was received."),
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
        name="control_change",
        kind="decision",
        description="The day from which the rule governs a branch, and who decided it.",
        loader="governance",
        key=(
            "repository",
            "branch",
        ),
        fields=(
            Field(
                "repository",
                "text",
                "The repository whose integration branch it is. The key starts with it.",
            ),
            Field("branch", "text", "The integration branch. The key."),
            Field(
                "controlled_from", "text", "The first day the rule governs commits on the branch."
            ),
            Field("decided_by", "text", "Who decided the day."),
            Field("reason", "text", "Why the day was chosen."),
            Field("recorded_at", "text", "When the row was written."),
            Field("plan", "text", "The part of the program's CM plan that names the milestone."),
            Field("decided_account", "text", "The signed-in account that recorded the day."),
        ),
    ),
    RecordType(
        name="control_commit",
        kind="decision",
        description=(
            "The commit from which the rule governs the branch, and who decided it: a converted"
            " branch's, or the commit of a release audited before the kit. The commits it reaches"
            " are kept as the branch's converted commits. A branch has one that stands, and a"
            " withdrawn one stays as a row of its own."
        ),
        loader="governance",
        key=("repository", "branch", "recorded_at"),
        fields=(
            Field(
                "repository",
                "text",
                "The repository whose integration branch it is. The key starts with it.",
            ),
            Field("branch", "text", "The integration branch. With `recorded_at`, the key."),
            Field("commit_id", "text", "The control commit's whole id."),
            Field("decided_by", "text", "Who decided the commit."),
            Field("reason", "text", "Why the commit was chosen."),
            Field("recorded_at", "text", "When the row was written."),
            Field(
                "kind",
                "text",
                "`converted`, where its commits read converted, or `audited release`, where they"
                " read before control.",
            ),
            Field("tag", "text", "The audited release's tag, for that kind."),
            Field(
                "audit",
                "text",
                "Where the record of the release's audit made before the kit is kept.",
            ),
            Field("plan", "text", "The part of the program's CM plan that names the milestone."),
            Field("withdrawn_by", "text", "Who withdrew the control commit."),
            Field("withdrawn_at", "text", "When it was withdrawn."),
            Field("withdrawn_reason", "text", "Why it was withdrawn."),
            Field("decided_account", "text", "The signed-in account that recorded the commit."),
            Field("withdrawn_account", "text", "The signed-in account that withdrew it."),
        ),
    ),
    RecordType(
        name="converted_commit",
        kind="bookkeeping",
        description=(
            "A commit the branch's control commit reaches, from the server's history of that"
            " commit. It reads converted in the branch list."
        ),
        loader="code",
        key=("repository", "branch", "commit_id"),
        fields=(
            Field(
                "repository",
                "text",
                "The repository whose integration branch it is. The key starts with it.",
            ),
            Field("branch", "text", "The integration branch. It and `commit_id` are the key."),
            Field("commit_id", "text", "The converted commit's whole id."),
        ),
    ),
    RecordType(
        name="commit_acceptance",
        kind="decision",
        description=(
            "A flagged commit on the integration branch that an acceptance covers, or that"
            " cm-kit 0.1.0 accepted on its own."
        ),
        loader="governance",
        key=("repository", "branch", "commit_id", "acceptance_id"),
        fields=(
            Field(
                "repository",
                "text",
                "The repository whose integration branch it is. The key starts with it.",
            ),
            Field(
                "branch",
                "text",
                "The integration branch. With `commit_id` and `acceptance_id`, the key.",
            ),
            Field("commit_id", "text", "The commit's id."),
            Field(
                "accepted_by", "text", "Who approved the acceptance, or who accepted the commit."
            ),
            Field("reason", "text", "Why it was accepted: the acceptance's justification."),
            Field("accepted_at", "text", "When it was approved or accepted."),
            Field(
                "acceptance_id",
                "text",
                "The acceptance that covers the commit, `A-` and a number, or blank for a commit"
                " cm-kit 0.1.0 accepted on its own.",
            ),
            Field("status", "text", "The commit's status in the branch list when it was proposed."),
            Field(
                "withdrawn_by",
                "text",
                "Who withdrew the acceptance cm-kit 0.1.0 made of the commit.",
            ),
            Field("withdrawn_at", "text", "When it was withdrawn."),
            Field(
                "accepted_account",
                "text",
                "The signed-in account that approved or accepted it.",
            ),
            Field("withdrawn_account", "text", "The signed-in account that withdrew it."),
        ),
    ),
    RecordType(
        name="closed_release",
        kind="decision",
        description=(
            "A release of the integration branch whose audit is decided, closed as the team's"
            " internal baseline, so the gate judges only the commits after it."
        ),
        loader="governance",
        key=("repository", "branch", "tag"),
        fields=(
            Field(
                "repository",
                "text",
                "The repository whose integration branch it is. The key starts with it.",
            ),
            Field("branch", "text", "The integration branch. With `tag`, the key."),
            Field("tag", "text", "The release's tag."),
            Field("commit_id", "text", "The commit the tag marked when the release was closed."),
            Field("decided_by", "text", "Who decided the close."),
            Field("reason", "text", "Why."),
            Field(
                "acceptance_id",
                "text",
                "The acceptance made of the findings accepted at the audit, if any.",
            ),
            Field("recorded_at", "text", "When the close was recorded."),
            Field("withdrawn_by", "text", "Who withdrew the close."),
            Field("withdrawn_at", "text", "When it was withdrawn."),
            Field("decided_account", "text", "The signed-in account that recorded the close."),
            Field("withdrawn_account", "text", "The signed-in account that withdrew it."),
        ),
    ),
    RecordType(
        name="closed_commit",
        kind="bookkeeping",
        description=(
            "A commit the newest closed release's commit reaches, from the server's history of"
            " that commit. Where its own status does not pass, it reads closed in the branch list."
        ),
        loader="code",
        key=("repository", "branch", "commit_id"),
        fields=(
            Field(
                "repository",
                "text",
                "The repository whose integration branch it is. The key starts with it.",
            ),
            Field("branch", "text", "The integration branch. With `commit_id`, the key."),
            Field("commit_id", "text", "The commit's whole id."),
        ),
    ),
    RecordType(
        name="commit_flag",
        kind="bookkeeping",
        description=(
            "The first time the kit judged a commit of the integration branch flagged, and the"
            " first time after that it read the commit as passing."
        ),
        loader="governance",
        key=("repository", "branch", "commit_id"),
        fields=(
            Field(
                "repository",
                "text",
                "The repository whose integration branch it is. The key starts with it.",
            ),
            Field("branch", "text", "The integration branch. With `commit_id`, the key."),
            Field("commit_id", "text", "The commit, as the branch list prints it."),
            Field("first_flagged_at", "text", "When it was first judged flagged."),
            Field("first_status", "text", "Its status then."),
            Field("settled_at", "text", "When it first read as passing after that."),
            Field("settled_as", "text", "Its status then, such as authorized or accepted."),
        ),
    ),
    RecordType(
        name="gate_step",
        description=(
            "The newest reading of the gate step in the pipeline a repository's Build policy"
            " names, on its integration branch."
        ),
        loader="pipeline",
        key=("repository",),
        fields=(
            Field("repository", "text", "The repository. The key."),
            Field(
                "reading",
                "text",
                "`present`, `absent`, or `continues on error`, as `cm pipeline policies` read it.",
            ),
            Field("detail", "text", "The pipeline and its file, or why the step is absent."),
            Field("read_at", "text", "When the server was read."),
        ),
    ),
    RecordType(
        name="acceptance",
        kind="decision",
        description=(
            "A person's acceptance of a departure from the rule on the integration branch: flagged"
            " commits, or a period in which the gate reports and does not stop."
        ),
        loader="governance",
        key=("repository", "branch", "acceptance_id"),
        fields=(
            Field(
                "repository",
                "text",
                "The repository whose integration branch it is. The key starts with it.",
            ),
            Field("branch", "text", "The integration branch. With `acceptance_id`, the key."),
            Field("acceptance_id", "text", "`A-` and a number, unique in the workspace."),
            Field("classification", "text", "`minor` or `major`."),
            Field("description", "text", "The departure and its effect."),
            Field("justification", "text", "Why it is accepted, and what refusing it would cost."),
            Field("effectivity", "text", "`commits` or `period`."),
            Field("until", "text", "The last day of a period, for a period."),
            Field("limitations", "text", "What the acceptance limits."),
            Field("cause", "text", "The condition that led to the departure."),
            Field("action", "text", "The corrective action that keeps it from recurring."),
            Field("owner", "text", "Who owns the corrective action."),
            Field("due", "text", "The day the corrective action is due."),
            Field("closure", "text", "How and when the acceptance closes."),
            Field("proposed_by", "text", "Who proposed it."),
            Field("proposed_at", "text", "When it was proposed."),
            Field("evidence", "text", "The evidence file of the proposed list."),
            Field(
                "disposition",
                "text",
                "`proposed`, `approved`, `deferred`, `disapproved`, or `closed`.",
            ),
            Field(
                "decided_by",
                "text",
                "Who approved, deferred, or disapproved it, the latest of those.",
            ),
            Field("decided_at", "text", "When."),
            Field("decision_reason", "text", "The reason given with that disposition."),
            Field("withdrawn_by", "text", "Who withdrew it."),
            Field("withdrawn_at", "text", "When it was withdrawn."),
            Field("closed_by", "text", "Who closed it, once its corrective action was done."),
            Field("closed_at", "text", "When it was closed."),
            Field("closed_reason", "text", "The reason given with the close."),
            Field(
                "due_note",
                "text",
                "Who set the corrective action's latest due day, with the account and when.",
            ),
            Field("proposed_account", "text", "The signed-in account that proposed it."),
            Field(
                "decided_account",
                "text",
                "The signed-in account that approved, deferred, or disapproved it.",
            ),
            Field("withdrawn_account", "text", "The signed-in account that withdrew it."),
            Field("closed_account", "text", "The signed-in account that closed it."),
        ),
    ),
    RecordType(
        name="atc_run",
        description="One run of ATC, as its store step recorded it in the evidence store.",
        loader="collect",
        key=("folder",),
        fields=(
            Field("folder", "text", "The run's folder under the evidence store. The key."),
            Field("repository", "text", "The repository the run examined."),
            Field("project", "text", "The project the pipeline is in."),
            Field("definition_id", "text", "The pipeline's id."),
            Field("build_id", "text", "The build's id."),
            Field("job_attempt", "integer", "The attempt of the job that produced the run."),
            Field("branch", "text", "The branch or the pull request merge ref the run examined."),
            Field("commit_hash", "text", "The commit the run examined."),
            Field("job_status", "text", "The job's status when the run was stored."),
            Field("atc_version", "text", "The ATC version that produced the run."),
            Field("stored_at", "text", "When the run was stored."),
            Field("files", "integer", "The count of evidence files the run record lists."),
            Field("collected_at", "text", "When the row was written."),
        ),
    ),
    RecordType(
        name="atc_evidence",
        description="One ATC run whose evidence the collect loaded into the store.",
        loader="collect",
        key=("folder",),
        fields=(
            Field("folder", "text", "The run's folder under the evidence store. The key."),
            Field("loaded_at", "text", "When the run's evidence was loaded."),
        ),
    ),
    RecordType(
        name="atc_verification",
        description=(
            "One record of a run's verification export. It ties a requirement to a test, with the"
            " result ATC read for it."
        ),
        loader="collect",
        key=("folder", "position"),
        fields=(
            Field("folder", "text", "The run the row came from."),
            Field(
                "position", "integer", "The record's place in the export. With `folder`, the key."
            ),
            Field(
                "requirement",
                "text",
                "The requirement. Blank for a test that traces to zero requirements, or to one"
                " ATC's requirement files lack.",
            ),
            Field("test_case", "text", "The test case. Blank for a requirement zero tests verify."),
            Field(
                "procedure",
                "text",
                "The test procedure, or the result's class and name for a test ATC names zero"
                " procedures for.",
            ),
            Field("sub_case", "text", "The sub-case of the test case."),
            Field("by_hand", "integer", "1 when a person verified the requirement by hand."),
            Field("result", "text", "The test's result in ATC's words, such as PASS or FAIL."),
            Field("status", "text", "Whether the test ran, in ATC's words."),
            Field("test_type", "text", "The test type, in ATC's words."),
            Field("environment", "text", "The test environment the result came from."),
            Field("result_time", "text", "When the test ran."),
            Field("requirement_type", "text", "The requirement's level, in ATC's words."),
        ),
    ),
    RecordType(
        name="atc_design",
        description=(
            "One record of a run's design trace. It ties a requirement to a design element."
        ),
        loader="collect",
        key=("folder", "position"),
        fields=(
            Field("folder", "text", "The run the row came from."),
            Field(
                "position", "integer", "The record's place in the export. With `folder`, the key."
            ),
            Field(
                "requirement",
                "text",
                "The requirement. Blank for a design element that traces to zero requirements.",
            ),
            Field("design_element", "text", "The design element."),
            Field("relation", "text", "traced, orphan, unpopulated, or derived."),
        ),
    ),
    RecordType(
        name="atc_test_total",
        description="The test counts of one test type in one run, from a test result summary.",
        loader="collect",
        key=("folder", "test_type", "name"),
        fields=(
            Field("folder", "text", "The run the row came from."),
            Field("test_type", "text", "The test type, in ATC's words. ALL is the whole run."),
            Field("name", "text", "The summary's name. With `folder` and `test_type`, the key."),
            Field("tests", "integer", "The count of tests."),
            Field("passes", "integer", "The count that passed."),
            Field("failures", "integer", "The count that failed."),
            Field("disabled", "integer", "The count that were switched off."),
            Field("seconds", "text", "The seconds the tests took."),
        ),
    ),
    RecordType(
        name="atc_source_trace",
        description="One trace comment ATC found in a source file in one run.",
        loader="collect",
        key=("folder", "position"),
        fields=(
            Field("folder", "text", "The run the row came from."),
            Field(
                "position", "integer", "The record's place in the export. With `folder`, the key."
            ),
            Field("requirement", "text", "The requirement the comment names."),
            Field("design_element", "text", "The design element the comment names."),
            Field(
                "file",
                "text",
                "The source file, from the top of the repository where the settings file names the"
                " sources folder.",
            ),
            Field("function", "text", "The function the comment is on."),
            Field("start_line", "integer", "The first line of the function."),
            Field("stop_line", "integer", "The last line of the function."),
            Field("status", "text", "ATC's status for the trace, such as POPULATED or ORPHAN."),
            Field("commit_hash", "text", "The commit the run examined."),
        ),
    ),
    RecordType(
        name="atc_implementation",
        description="Whether one requirement has code behind it in one run.",
        loader="collect",
        key=("folder", "requirement"),
        fields=(
            Field("folder", "text", "The run the row came from."),
            Field("requirement", "text", "The requirement. With `folder`, the key."),
            Field(
                "state",
                "text",
                "implemented, for a source file of its own or of a requirement beneath it, or"
                " unimplemented.",
            ),
            Field(
                "reason",
                "text",
                "The reason ATC's files give for a requirement that zero source files implement.",
            ),
        ),
    ),
    RecordType(
        name="atc_authorship",
        description="One author of one artifact, as a run's authorship export states it.",
        loader="collect",
        key=("folder", "position"),
        fields=(
            Field("folder", "text", "The run the row came from."),
            Field(
                "position", "integer", "The record's place in the export. With `folder`, the key."
            ),
            Field("artifact", "text", "The artifact, such as a requirement or a test case."),
            Field("kind", "text", "The kind of artifact, in ATC's words."),
            Field("author", "text", "The author's name."),
            Field("authored_at", "text", "When the author committed the artifact."),
            Field("commit_hash", "text", "The commit the run examined."),
        ),
    ),
    RecordType(
        name="atc_requirement_parent",
        description="One parent of one requirement in one run, with the parent's specification.",
        loader="collect",
        key=("folder", "requirement", "parent"),
        fields=(
            Field("folder", "text", "The run the row came from."),
            Field("requirement", "text", "The requirement."),
            Field(
                "parent",
                "text",
                "The parent as ATC traced it. Blank for a top requirement, which traces to zero"
                " parents.",
            ),
            Field("level", "text", "The requirement's level, in ATC's words."),
            Field("verification_method", "text", "How the requirement is verified."),
            Field(
                "specification",
                "text",
                "The specification of the settings file the parent belongs to, blank when ATC"
                " leaves"
                " it out.",
            ),
        ),
    ),
    RecordType(
        name="delivery_bundle",
        description="One Git bundle built from a release tag for delivery, with its checksum.",
        loader="document",
        key=("tag",),
        fields=(
            Field("tag", "text", "The release's tag. The key."),
            Field("commit_id", "text", "The commit the tag marks in the repository bundled."),
            Field("file", "text", "The path of the bundle file."),
            Field("sha256", "text", "The SHA-256 of the bundle file when it was built."),
            Field("built_at", "text", "When the bundle was built."),
        ),
    ),
    RecordType(
        name="work_item_state_category",
        description="A state of a work item type, with the category the server gives it.",
        loader="work-items",
        key=("type", "state"),
        fields=(
            Field("type", "text", "The work item type. With `state`, the key."),
            Field("state", "text", "The state's name."),
            Field(
                "category",
                "text",
                "Proposed, InProgress, Resolved, Completed, or Removed, as the server gave it.",
            ),
        ),
    ),
    RecordType(
        name="iteration",
        description="An iteration of the project, as the server lists it, with its days.",
        loader="work-items",
        key=("path",),
        fields=(
            Field(
                "path", "text", "The iteration's path, written as a work item names it. The key."
            ),
            Field("start", "text", "Its first day, YYYY-MM-DD, where the server gives one."),
            Field("finish", "text", "Its last day, YYYY-MM-DD, where the server gives one."),
        ),
    ),
    RecordType(
        name="load_run",
        kind="bookkeeping",
        description="One run of a loader, with when it ran and what it counted.",
        loader="every",
        key=("id",),
        fields=(
            Field("id", "integer", "The run's number, assigned by the store."),
            Field("loader", "text", "The loader's name, such as work-items."),
            Field("started", "text", "When the run started."),
            Field("finished", "text", "When the run finished."),
            Field("counts", "text", "The run's counts as JSON."),
            Field(
                "dry_run",
                "integer",
                "0. A dry run rolls back, and its row goes with the rest of its writes.",
            ),
        ),
    ),
    RecordType(
        name="work_item_release",
        description=(
            "The earliest release that delivers a work item: the tag that reaches one of the"
            " commits the work item's completed pull requests brought, and the fewest commits."
        ),
        loader="tags",
        key=("work_item_id",),
        fields=(
            Field("work_item_id", "integer", "The work item. The key."),
            Field("tag", "text", "The release's tag."),
            Field("repository", "text", "The repository the tag is in."),
            Field("tagged_at", "text", "When the tag was made, as the tag record gives it."),
        ),
    ),
    RecordType(
        name="pi_objective",
        description=(
            "One PI objective from the release train's sheet, as one load read it. Each load keeps"
            " its rows."
        ),
        loader="objectives",
        key=("id",),
        fields=(
            Field("id", "integer", "The row's number, assigned by the store. The key."),
            Field("increment", "text", "The program increment."),
            Field("area_path", "text", "The team's area path."),
            Field("objective", "text", "The objective."),
            Field("committed", "integer", "1 for a committed objective, 0 for an uncommitted one."),
            Field("planned", "integer", "The business value planned, from 1 to 10."),
            Field("achieved", "integer", "The business value achieved, from 1 to 10, if assessed."),
            Field("loaded_at", "text", "When the load ran."),
        ),
    ),
    RecordType(
        name="atc_measure",
        description=(
            "One measure of one ATC run: a numeric field of a summary export, such as the code"
            " coverage summary or the traceability summary, named by the export's kind and the"
            " field's path."
        ),
        loader="collect",
        key=("folder", "kind", "part", "measure"),
        fields=(
            Field("folder", "text", "The run's folder under the evidence store."),
            Field("kind", "text", "The export's kind, such as traceability-summary."),
            Field(
                "part",
                "text",
                "The test type or the name the record gives. The empty string `''` for the export's"
                " `ALL` record and for the record named for the project.",
            ),
            Field(
                "measure",
                "text",
                "The field's path in the record, such as the orphan count, `orphan_count`.",
            ),
            Field("value", "real", "The field's value. A flag is 1 or 0."),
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
    RecordType(
        name="account",
        description=(
            "One account that is a direct member of a group of the project on the work tracking"
            " server, as the latest people load read it. A build service's account is one too."
        ),
        loader="people",
        key=("unique_name",),
        exported=False,
        fields=(
            Field(
                "unique_name",
                "text",
                "The account's domain and sign-in name, joined by a backslash. The key.",
            ),
            Field(
                "display_name",
                "text",
                "The name the server shows for the account, the person's own where they set one.",
            ),
        ),
    ),
    RecordType(
        name="group_member",
        description=(
            "One account's direct membership of one group of the project, as the latest people"
            " load read it. A team's group is one of the project's groups."
        ),
        loader="people",
        key=("group_name", "unique_name"),
        exported=False,
        fields=(
            Field("group_name", "text", "The group's name. With `unique_name`, the key."),
            Field("unique_name", "text", "The account's unique name."),
        ),
    ),
)


def by_name(name: str) -> RecordType:
    """Return the record type with the name."""
    for record_type in RECORD_TYPES:
        if record_type.name == name:
            return record_type
    raise KeyError(name)


def _writer(record_type: RecordType) -> str:
    if record_type.loader == "every":
        return "Owned by the `record` module and written by every loader."
    asked = (
        ""
        if record_type.exported
        else (f" `cm record export` writes it only where `--type {record_type.name}` names it.")
    )
    return (
        f"Owned by the `{record_type.module}` module and written by the {record_type.loader}"
        f" loader.{asked}"
    )


KINDS = {
    "fact": "a fact, read from a system or made by the kit's own runs",
    "decision": "a decision, a record a person makes",
    "copy": "a copy of a record the CMDB keeps, from the CMDB module's exchange sheets",
    "bookkeeping": "the kit's own bookkeeping, or rows worked out from other rows",
}


def _title(name: str) -> str:
    """Return a table's name as a heading, with an acronym in capitals."""
    return " ".join(word.upper() if word in ACRONYMS else word.title() for word in name.split("_"))


def markdown() -> str:
    """Render the records reference page."""
    lines = [
        "# Records",
        "",
        "A record type has a table of its own, and"
        " one module owns it, which means that module writes it and the others read it. The page"
        " is generated from the kit's definitions by `cm record types --markdown`.",
        "",
    ]
    for record_type in RECORD_TYPES:
        key = " with ".join(f"`{k}`" for k in record_type.key)
        lines += [
            f"## {_title(record_type.name)}",
            "",
            f"Table `{record_type.name}`. {record_type.description} {_writer(record_type)}"
            f" It is {KINDS[record_type.kind]}."
            f" Its key is {key}.",
            "",
            "| Field | Type | Description |",
            "| --- | --- | --- |",
        ]
        lines += [f"| `{f.name}` | {f.type} | {f.description} |" for f in record_type.fields]
        lines.append("")
    return "\n".join(lines)


def as_json() -> str:
    """Render the definitions as JSON."""
    return json.dumps([asdict(t) for t in RECORD_TYPES], indent=2)
