"""The record types the excerpt module owns."""

from cmkit.store.types.model import Field, RecordType

TYPES: tuple[RecordType, ...] = (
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
)
