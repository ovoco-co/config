"""What every ProblemDeclarations adapter must do. Each test takes a fresh, empty adapter."""

from cmkit.database.problem_declarations import (
    DeclaredProblem,
    ProblemDeclaration,
    ProblemDeclarations,
    standing,
)


def _declared(number: int = 1, repository: str = "app") -> ProblemDeclaration:
    return ProblemDeclaration(
        repository,
        "v1.0",
        number,
        declared_on="2026-12-01",
        source="tagged",
        recorded_at="2026-12-15T09:00:00Z",
        problems=2,
        area="Program\\App",
        listed=[
            DeclaredProblem(7, "Defect", "Crash on save", "Active"),
            DeclaredProblem(12, "Discrepancy Report", "Wrong total", "New", "DR"),
        ],
    )


def none_is_held_at_first(declarations: ProblemDeclarations) -> None:
    assert declarations.of_release("app", "v1.0") == []


def a_declaration_reads_back_whole(declarations: ProblemDeclarations) -> None:
    declarations.add(_declared())
    assert declarations.of_release("APP", "v1.0") == [_declared()]


def declaring_again_keeps_the_earlier_withdrawn(declarations: ProblemDeclarations) -> None:
    declarations.add(_declared())
    earlier = _declared()
    earlier.withdrawn_by, earlier.withdrawn_at = "Lead", "2026-12-16T09:00:00Z"
    earlier.withdrawn_reason, earlier.withdrawn_account = "missed one", "corp/lead"
    declarations.withdraw(earlier)
    declarations.add(_declared(2))
    held = declarations.of_release("app", "v1.0")
    assert [d.number for d in held] == [1, 2]
    assert held[0] == earlier
    assert standing(held) == _declared(2)


def each_repository_keeps_its_own(declarations: ProblemDeclarations) -> None:
    declarations.add(_declared())
    declarations.add(_declared(repository="other"))
    assert [d.repository for d in declarations.of_release("app", "v1.0")] == ["app"]


ALL = [
    none_is_held_at_first,
    a_declaration_reads_back_whole,
    declaring_again_keeps_the_earlier_withdrawn,
    each_repository_keeps_its_own,
]
