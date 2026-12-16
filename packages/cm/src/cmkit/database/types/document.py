"""The record types the document module owns."""

from cmkit.database.types.model import Field, RecordType

TYPES: tuple[RecordType, ...] = (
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
)
