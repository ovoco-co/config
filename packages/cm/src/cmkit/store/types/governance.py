"""The record types the governance module owns."""

from cmkit.store.types.model import Field, RecordType

TYPES: tuple[RecordType, ...] = (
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
