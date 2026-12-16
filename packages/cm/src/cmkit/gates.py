"""Each repository's gate step reading, kept with the workspace's facts and read back."""

from collections.abc import Iterable

from cmkit.database import records


def keep(readings: Iterable[tuple[str, str, str]], read_at: str) -> None:
    """Keep each repository's reading and detail, in place of the one before."""
    session = records.current()
    for repository, reading_, detail in readings:
        session.facts.replace(
            "gate_step",
            [{"repository": repository, "reading": reading_, "detail": detail, "read_at": read_at}],
            {"repository": repository},
        )
    session.commit()


def reading(repository: str) -> tuple[str, str, str] | None:
    """Return the repository's newest gate step reading, its detail, and when, or None."""
    found = next(
        (
            r
            for r in records.current().facts.rows("gate_step")
            if str(r["repository"]).casefold() == repository.casefold()
        ),
        None,
    )
    if found is None:
        return None
    return str(found["reading"]), str(found["detail"] or ""), str(found["read_at"])
