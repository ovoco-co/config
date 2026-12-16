"""Problem declarations: the port, its records, and the SQL Server adapter.

A release declares the problems open on its day: defects and discrepancy reports, each with its
state then. A declaration made again is a new one with the next number; the earlier stays,
marked withdrawn with who, when and why. The records are kept for the tag's repository.
"""

from dataclasses import dataclass, field
from typing import Any, Protocol

from kitcore import sqlserver

from cmkit.database import convert


@dataclass
class DeclaredProblem:
    """One problem a declaration lists, with its state on the release's day."""

    work_item_id: int
    type: str | None = None
    title: str | None = None
    state: str | None = None
    category: str | None = None


@dataclass
class ProblemDeclaration:
    """One declaration of a release's problems, with the problems it lists."""

    repository: str
    tag: str
    number: int
    declared_on: str | None = None
    source: str | None = None
    recorded_at: str | None = None
    problems: int | None = None
    area: str | None = None
    withdrawn_by: str | None = None
    withdrawn_at: str | None = None
    withdrawn_reason: str | None = None
    withdrawn_account: str | None = None
    listed: list[DeclaredProblem] = field(default_factory=list)


class ProblemDeclarations(Protocol):
    """What the release module needs of the problem declarations."""

    def of_release(self, repository: str, tag: str) -> list[ProblemDeclaration]:
        """Return the release's declarations by number, each with the problems it lists."""
        ...

    def add(self, declaration: ProblemDeclaration) -> None:
        """Keep a new declaration and the problems it lists."""
        ...

    def withdraw(self, declaration: ProblemDeclaration) -> None:
        """Keep the declaration's withdrawal: who, when, why, and the account."""
        ...


def standing(declarations: list[ProblemDeclaration]) -> ProblemDeclaration | None:
    """Return the declaration not withdrawn, or None."""
    return next((d for d in declarations if not d.withdrawn_at), None)


HEAD = (
    "declared_on",
    "source",
    "recorded_at",
    "problems",
    "area",
    "withdrawn_by",
    "withdrawn_at",
    "withdrawn_reason",
    "withdrawn_account",
)
TIMES = ("recorded_at", "withdrawn_at")
LISTED = ("work_item_id", "type", "title", "state", "category")


def _from_sql(name: str, value: Any) -> Any:
    if name in TIMES:
        return convert.from_time(value)
    if name == "declared_on":
        return convert.from_day(value)
    return value


def _to_sql(name: str, value: Any) -> Any:
    if name in TIMES:
        return convert.to_time(value)
    if name == "declared_on":
        return convert.to_day(value)
    return value


class SqlServerProblemDeclarations:
    """The declarations in the CM database's records schema, over a unit of work's connection."""

    def __init__(self, connection: Any) -> None:
        """Keep the connection; the unit of work that opened it commits or rolls back."""
        self._connection = connection

    def of_release(self, repository: str, tag: str) -> list[ProblemDeclaration]:
        """Return the release's declarations by number, each with the problems it lists."""
        heads = sqlserver.query(
            self._connection,
            f"SELECT [repository], [number], {', '.join(f'[{c}]' for c in HEAD)}"
            " FROM [records].[problem_declaration] WHERE [repository] = %s AND [tag] = %s"
            " ORDER BY [number];",
            (repository, tag),
        )
        rows = sqlserver.query(
            self._connection,
            f"SELECT [declaration], {', '.join(f'[{c}]' for c in LISTED)}"
            " FROM [records].[declared_problem] WHERE [repository] = %s AND [tag] = %s"
            " ORDER BY [declaration], [work_item_id];",
            (repository, tag),
        )
        found = []
        for stored, number, *values in heads:
            held = {n: _from_sql(n, v) for n, v in zip(HEAD, values, strict=True)}
            listed = [
                DeclaredProblem(**dict(zip(LISTED, rest, strict=True)))
                for declaration, *rest in rows
                if declaration == number
            ]
            found.append(ProblemDeclaration(stored, tag, int(number), **held, listed=listed))
        return found

    def add(self, declaration: ProblemDeclaration) -> None:
        """Keep a new declaration and the problems it lists."""
        key = (declaration.repository, declaration.tag)
        head = ("repository", "tag", "number", *HEAD)
        sqlserver.execute(
            self._connection,
            f"INSERT INTO [records].[problem_declaration] ({', '.join(f'[{c}]' for c in head)})"
            f" VALUES ({', '.join(['%s'] * len(head))});",
            (
                *key,
                declaration.number,
                *(_to_sql(c, getattr(declaration, c)) for c in HEAD),
            ),
        )
        listed = ("repository", "tag", "declaration", *LISTED)
        for problem in declaration.listed:
            sqlserver.execute(
                self._connection,
                f"INSERT INTO [records].[declared_problem] ({', '.join(f'[{c}]' for c in listed)})"
                f" VALUES ({', '.join(['%s'] * len(listed))});",
                (*key, declaration.number, *(getattr(problem, c) for c in LISTED)),
            )

    def withdraw(self, declaration: ProblemDeclaration) -> None:
        """Keep the declaration's withdrawal: who, when, why, and the account."""
        sqlserver.execute(
            self._connection,
            "UPDATE [records].[problem_declaration] SET [withdrawn_by] = %s,"
            " [withdrawn_at] = %s, [withdrawn_reason] = %s, [withdrawn_account] = %s"
            " WHERE [repository] = %s AND [tag] = %s AND [number] = %s;",
            (
                declaration.withdrawn_by,
                convert.to_time(declaration.withdrawn_at),
                declaration.withdrawn_reason,
                declaration.withdrawn_account,
                declaration.repository,
                declaration.tag,
                declaration.number,
            ),
        )
