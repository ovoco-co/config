"""The record types the service module owns."""

from cmkit.store.types.model import Field, RecordType

TYPES: tuple[RecordType, ...] = (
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
)
