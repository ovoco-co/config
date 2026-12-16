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
)
