"""cm settings check reads each repository from its own collection's server."""

from typing import Any

from cmkit.configuration import check

APP: dict[str, Any] = {
    "work_tracking": {"collection": "https://ado.example/Main"},
    "settings": {"repository": "cfg"},
    "repositories": {
        "cfg": {"project": "Payments", "integration_branch": "main"},
        "app": {"project": "Payments", "integration_branch": "develop"},
        "billing": {
            "project": "Partner",
            "integration_branch": "main",
            "collection": "https://ado.example/Partner",
        },
    },
}


class Reader:
    """A server with no files, builds, repositories or groups, which notes what it's asked."""

    def __init__(self, server: str, asked: list[tuple[str, str]]) -> None:
        self.server = server
        self.asked = asked

    def file_text(self, project: str, name: str, path: str, branch: str) -> str | None:
        self.asked.append((self.server, f"{project}/{name}"))
        return None

    def build_definition(self, project: str, name: str) -> None:
        return None

    def repository_list(self, project: str) -> list[tuple[str, str]]:
        self.asked.append((self.server, f"list {project}"))
        return []

    def groups_named(self, group: str) -> list[tuple[str, str]]:
        return []


def test_each_repository_and_project_is_read_from_its_own_server() -> None:
    asked: list[tuple[str, str]] = []
    servers = {"cfg": "Main", "app": "Main", "billing": "Partner"}

    def readers(name: str) -> Any:
        return Reader(servers[name], asked)

    check.read_facts(APP, readers, None)
    assert ("Main", "Payments/app") in asked
    assert ("Partner", "Partner/billing") in asked
    assert ("Main", "list Payments") in asked
    assert ("Partner", "list Partner") in asked
