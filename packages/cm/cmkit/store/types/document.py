"""The record types the document module owns."""

from cmkit.store.types.model import Field, RecordType

TYPES: tuple[RecordType, ...] = (
    RecordType(
        name="document_revision",
        kind="copy",
        description="One approved revision of a controlled document, with a checksum of its file.",
        loader="document",
        key=("document_key", "revision"),
        fields=(
            Field("document_key", "text", "The document's identifier in lower case."),
            Field("document", "text", "The document's identifier as the sheet spells it."),
            Field("title", "text", "The document's title."),
            Field("revision", "text", "The revision. With `document_key`, the key."),
            Field("approved_on", "text", "The day the revision was approved."),
            Field("approved_by", "text", "Who approved it."),
            Field("file", "text", "The path of the revision's file in the library."),
            Field("sha256", "text", "The SHA-256 checksum of the file when it was registered."),
            Field("registered_at", "text", "When the row was written."),
        ),
    ),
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
        name="contract_deliverable",
        kind="copy",
        description=(
            "One item of the contract data requirements list, from the CMDB module's exchange."
        ),
        loader="document",
        key=("contract_key", "delivery_order_key", "cdrl_key"),
        fields=(
            Field(
                "contract_key",
                "text",
                "The contract number in lower case. With `delivery_order_key` and `cdrl_key`,"
                " the key.",
            ),
            Field("delivery_order_key", "text", "The delivery order's number in lower case."),
            Field("cdrl_key", "text", "The CDRL's number in lower case."),
            Field("cdrl", "text", "The CDRL's number as the sheet spells it, such as A001."),
            Field("title", "text", "The deliverable's title."),
            Field("did", "text", "The data item description it is prepared to."),
            Field("contract", "text", "The contract number."),
            Field("delivery_order", "text", "The delivery order under the contract."),
            Field("direction", "text", "Whether the deliverable is owed or received."),
            Field("loaded_at", "text", "When the row was written."),
            Field("clin", "text", "The contract line item the deliverable is priced under."),
            Field("charge_code", "text", "The charge code its work is charged to."),
            Field("did_revision", "text", "The revision of the data item description."),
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
