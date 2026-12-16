"""The record types the governance module owns."""

from cmkit.store.types.model import Field, RecordType

TYPES: tuple[RecordType, ...] = (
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
)
