"""The record types the install module owns."""

from cmkit.store.types.model import Field, RecordType

TYPES: tuple[RecordType, ...] = (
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
)
