"""An in-memory DocumentChecksums, for unit tests of the document commands."""

from copy import deepcopy

from cmkit.database.document_checksums import DocumentChecksum


class FakeDocumentChecksums:
    """Checksums kept by document key and revision."""

    def __init__(self) -> None:
        self.held: dict[tuple[str, str], DocumentChecksum] = {}

    def listed(self) -> list[DocumentChecksum]:
        return [deepcopy(c) for _, c in sorted(self.held.items())]

    def with_hash(self, sha256: str) -> list[DocumentChecksum]:
        return [c for c in self.listed() if c.sha256 == sha256]

    def put(self, checksum: DocumentChecksum) -> None:
        self.held[(checksum.document_key, checksum.revision)] = deepcopy(checksum)
