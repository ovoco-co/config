"""What every DocumentChecksums adapter must do. Each test takes a fresh, empty adapter."""

from cmkit.database.document_checksums import DocumentChecksum, DocumentChecksums

HASH = "a" * 64


def _registered(key: str = "sdd", revision: str = "B", sha: str = HASH) -> DocumentChecksum:
    return DocumentChecksum(key, revision, sha, "SDD", f"library/{key}-{revision}.pdf", "t")


def _at(found: DocumentChecksum) -> DocumentChecksum:
    found.registered_at = "2026-12-15T09:00:00Z"
    return found


def none_is_held_at_first(checksums: DocumentChecksums) -> None:
    assert checksums.listed() == []
    assert checksums.with_hash(HASH) == []


def a_checksum_reads_back_whole(checksums: DocumentChecksums) -> None:
    checksums.put(_at(_registered()))
    assert checksums.listed() == [_at(_registered())]


def a_moved_file_replaces_the_place(checksums: DocumentChecksums) -> None:
    checksums.put(_at(_registered()))
    moved = _at(_registered())
    moved.file = "archive/sdd-B.pdf"
    checksums.put(moved)
    assert checksums.listed() == [moved]


def revisions_are_listed_in_order_and_found_by_hash(checksums: DocumentChecksums) -> None:
    checksums.put(_at(_registered("sdd", "C", "c" * 64)))
    checksums.put(_at(_registered("icd", "A")))
    checksums.put(_at(_registered("sdd", "B")))
    assert [(c.document_key, c.revision) for c in checksums.listed()] == [
        ("icd", "A"),
        ("sdd", "B"),
        ("sdd", "C"),
    ]
    assert [(c.document_key, c.revision) for c in checksums.with_hash(HASH)] == [
        ("icd", "A"),
        ("sdd", "B"),
    ]


ALL = [
    none_is_held_at_first,
    a_checksum_reads_back_whole,
    a_moved_file_replaces_the_place,
    revisions_are_listed_in_order_and_found_by_hash,
]
