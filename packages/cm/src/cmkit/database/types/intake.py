"""The record types the intake module owns."""

from cmkit.database.types.model import Field, RecordType

TYPES: tuple[RecordType, ...] = (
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
)
