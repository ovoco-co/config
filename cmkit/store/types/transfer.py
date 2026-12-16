"""The record types the transfer module owns."""

from cmkit.store.types.model import Field, RecordType

TYPES: tuple[RecordType, ...] = (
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
)
