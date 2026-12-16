"""The record types the record module owns."""

from cmkit.database.types.model import Field, RecordType

TYPES: tuple[RecordType, ...] = (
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
