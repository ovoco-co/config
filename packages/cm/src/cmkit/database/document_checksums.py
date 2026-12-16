"""Document checksums: the port, its record, and the SQL Server adapter.

When a person registers the CMDB's approved revisions, cm-kit takes each file's SHA-256 and
keeps it with where the file was. `cm document verify` compares the file with it later, and
`cm record find` names the revision a file is.
"""

from dataclasses import dataclass
from typing import Any, Protocol

from kitcore import sqlserver

from cmkit.database import convert


@dataclass
class DocumentChecksum:
    """One revision's file as registered: where it was, and its SHA-256."""

    document_key: str
    revision: str
    sha256: str
    document: str | None = None
    file: str | None = None
    registered_at: str | None = None


class DocumentChecksums(Protocol):
    """What the document commands and the record search need of the checksums."""

    def listed(self) -> list[DocumentChecksum]:
        """Return every registered revision, by document and revision."""
        ...

    def with_hash(self, sha256: str) -> list[DocumentChecksum]:
        """Return each registered revision whose file had the hash, by document and revision."""
        ...

    def put(self, checksum: DocumentChecksum) -> None:
        """Keep the revision's checksum, replacing the one held for it."""
        ...


COLUMNS = ("document_key", "revision", "sha256", "document", "file", "registered_at")


class SqlServerDocumentChecksums:
    """The checksums in the CM database's records schema, over a unit of work's connection."""

    def __init__(self, connection: Any) -> None:
        """Keep the connection; the unit of work that opened it commits or rolls back."""
        self._connection = connection

    def _select(self, where: str, values: tuple[str, ...]) -> list[DocumentChecksum]:
        rows = sqlserver.query(
            self._connection,
            f"SELECT {', '.join(f'[{c}]' for c in COLUMNS)} FROM [records].[document_checksum]"
            f" WHERE {where} ORDER BY [document_key], [revision];",
            values,
        )
        found = []
        for row in rows:
            held: dict[str, Any] = dict(zip(COLUMNS, row, strict=True))
            held["registered_at"] = convert.from_time(held["registered_at"])
            found.append(DocumentChecksum(**held))
        return found

    def listed(self) -> list[DocumentChecksum]:
        """Return every registered revision, by document and revision."""
        return self._select("1 = 1", ())

    def with_hash(self, sha256: str) -> list[DocumentChecksum]:
        """Return each registered revision whose file had the hash, by document and revision."""
        return self._select("[sha256] = %s", (sha256,))

    def put(self, checksum: DocumentChecksum) -> None:
        """Keep the revision's checksum: change the held row, or add one."""
        values = (
            checksum.sha256,
            checksum.document,
            checksum.file,
            convert.to_time(checksum.registered_at),
        )
        key = (checksum.document_key, checksum.revision)
        sqlserver.execute(
            self._connection,
            "UPDATE [records].[document_checksum] SET [sha256] = %s, [document] = %s,"
            " [file] = %s, [registered_at] = %s WHERE [document_key] = %s AND [revision] = %s;",
            (*values, *key),
        )
        held = sqlserver.query(
            self._connection,
            "SELECT COUNT(*) FROM [records].[document_checksum]"
            " WHERE [document_key] = %s AND [revision] = %s;",
            key,
        )
        if not held[0][0]:
            sqlserver.execute(
                self._connection,
                "INSERT INTO [records].[document_checksum]"
                f" ({', '.join(f'[{c}]' for c in COLUMNS)})"
                f" VALUES ({', '.join(['%s'] * len(COLUMNS))});",
                (*key, *values),
            )
