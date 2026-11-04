"""The acceptance scenarios of setting up the project's work item types."""

import json
from pathlib import Path
from typing import Any, ClassVar

import pytest

from cmkit import cli
from cmkit.ado import CredentialRefused
from cmkit.project import setup

WORKSPACE = (
    '[workspace]\nname = "Demo"\nnetwork = "north"\n'
    '[work_tracking]\ncollection = "http://server/DefaultCollection"\nproject = "Demo"\n'
)
GROUP = "11111111-1111-1111-1111-111111111111"
OTHER = "22222222-2222-2222-2222-222222222222"
GROUPS = (
    "Product Owners",
    "Team Leads",
    "Project Leads",
    "Build Engineers",
    "Configuration Management",
)
CODE = '[code]\nrepository = "Demo"\nintegration_branch = "develop"\n'
TOKEN = "repoV2/p/Demo-id"


def _rule(group: str) -> dict[str, Any]:
    return {
        "conditions": [{"conditionType": "whenCurrentUserIsNotMemberOfGroup", "value": group}],
        "actions": [
            {"actionType": "disallowValue", "targetField": "System.State", "value": "Approved"}
        ],
    }


class Server:
    """A process the test shapes, which records each write and applies it."""

    customization: ClassVar[str] = "inherited"
    states: ClassVar[dict[str, list[str]]] = {}
    on_types: ClassVar[list[str]] = []
    rules: ClassVar[dict[str, list[dict[str, Any]]]] = {}
    writes: ClassVar[list[tuple[str, ...]]] = []
    refuse: ClassVar[bool] = False
    found_groups: ClassVar[list[tuple[str, str, str, tuple[str, ...]]]] = []
    acls: ClassVar[dict[str, dict[str, tuple[int, int, int]]]] = {}

    def __init__(self, collection: str, token: str) -> None:
        pass

    @classmethod
    def reset(cls, approved: bool = True, rule: str | None = GROUP) -> None:
        start = ["New", "Approved", "Removed"] if approved else ["New", "Removed"]
        cls.customization = "inherited"
        cls.states = {"Demo.Feature": list(start), "Demo.Bug": list(start)}
        cls.on_types = []
        cls.rules = {k: [_rule(rule)] if rule else [] for k in cls.states}
        cls.writes = []
        cls.refuse = False
        cls.found_groups = [("c-id", "d;c", "Contributors", ())] + [
            (f"{name}-id", f"d;{name}", name, ("d;c",)) for name in GROUPS
        ]
        cls.acls = {}

    def project_process(self, project: str) -> str:
        return "p1"

    def process(self, process: str) -> dict[str, Any]:
        name = "Agile" if self.customization == "system" else "Demo Agile"
        return {
            "name": name,
            "customizationType": self.customization,
            "projects": [{"name": "Demo"}, {"name": "Other"}],
        }

    def process_types(self, process: str) -> list[dict[str, Any]]:
        return [
            {"referenceName": k, "name": k.split(".")[1], "customization": "inherited"}
            for k in self.states
        ]

    def process_states(self, process: str, kind: str) -> list[dict[str, Any]]:
        return [{"name": s} for s in self.states[kind]]

    def process_fields(self, process: str, kind: str) -> list[dict[str, Any]]:
        return [{"referenceName": f} for f in self.on_types if f.startswith(kind + ":")]

    def process_rules(self, process: str, kind: str) -> list[dict[str, Any]]:
        return self.rules[kind]

    def fields(self) -> list[dict[str, Any]]:
        return []

    def group_id(self, project: str, group: str) -> str | None:
        return GROUP if any(name == group for _, _, name, _ in self.found_groups) else None

    def identity_names(self, ids: list[str]) -> dict[str, str]:
        return {OTHER: "[Demo]\\Feature Approvers"}

    def _write(self, *call: str) -> None:
        if self.refuse:
            raise CredentialRefused("http://server/DefaultCollection refused the credential (403)")
        type(self).writes.append(call)

    def copy_type(self, process: str, parent: str) -> str:
        self._write("copy", parent)
        return parent

    def make_type(self, process: str, name: str) -> str:
        self._write("make type", name)
        return name

    def add_state(self, process: str, kind: str, name: str, category: str) -> None:
        self._write("state", kind, name, category)
        self.states[kind].append(name)

    def make_field(self, name: str, reference: str) -> None:
        self._write("make field", name, reference)

    def add_field(self, process: str, kind: str, reference: str) -> None:
        self._write("field", kind, reference)

    def add_rule(self, process: str, kind: str, state: str, group: str) -> None:
        self._write("rule", kind, state, group)

    def layout(self, process: str, kind: str) -> dict[str, Any]:
        return {"pages": [{"id": "p", "sections": [{"id": "s", "groups": []}]}]}

    def add_form_group(self, process: str, kind: str, page: str, section: str, label: str) -> str:
        self._write("group", kind)
        return "g"

    def add_control(self, process: str, kind: str, group: str, reference: str) -> None:
        self._write("control", kind, reference)

    def project_scope(self, project: str) -> tuple[str, str]:
        return "scope-id", "S-1-9-1"

    def groups(self, scope: str) -> list[tuple[str, str, str, tuple[str, ...]]]:
        return list(self.found_groups)

    def make_group(self, scope: str, descriptor: str, name: str, description: str) -> str:
        self._write("make group", name, description)
        self.found_groups.append((f"{name}-id", f"d;{name}", name, ()))
        return f"{name}-id"

    def add_member(self, group: str, member: str) -> None:
        self._write("member", group, member)
        found = type(self).found_groups
        found[:] = [(i, d, n, (*m, "d;c") if i == member else m) for i, d, n, m in found]

    def identity_descriptor(self, name: str) -> str | None:
        return "d;bs"

    def repository(self, project: str, name: str) -> tuple[str, str]:
        return f"{name}-id", "p"

    def acl(
        self, token: str, descriptors: list[str] | None = None
    ) -> dict[str, tuple[int, int, int]]:
        return dict(self.acls.get(token, {}))

    def descriptor_names(self, descriptors: list[str]) -> dict[str, str]:
        return {d: d.split(";")[1] for d in descriptors}

    def grant(self, token: str, descriptor: str, bits: int) -> None:
        self._write("grant", token, descriptor, str(bits))
        allow, deny, effective = self.acls.setdefault(token, {}).get(descriptor, (0, 0, 0))
        self.acls[token][descriptor] = (allow | bits, deny, effective | bits)


@pytest.fixture(autouse=True)
def fake_server(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(setup, "Client", Server)
    monkeypatch.setenv("CM_TOKEN", "secret-token")
    Server.reset()


def run(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], *more: str, extra: str = ""
) -> tuple[int, str]:
    (tmp_path / "settings.toml").write_text(WORKSPACE + extra)
    code = cli.main(["--workspace", str(tmp_path), "project", "setup", *more])
    captured = capsys.readouterr()
    return code, captured.out + captured.err


def test_a_missing_approved_state_reads_absent_and_nothing_is_sent(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    Server.reset(approved=False)
    code, out = run(tmp_path, capsys)
    assert code == 1
    assert any(
        "Feature" in line and "Approved" in line and "absent" in line for line in out.splitlines()
    )
    assert Server.writes == []


def test_the_write_adds_the_state_and_reads_it_added(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    Server.reset(approved=False)
    code, out = run(tmp_path, capsys, "--write")
    assert code == 0
    assert ("state", "Demo.Feature", "Approved", "Proposed") in Server.writes
    assert any("Approved" in line and "added" in line for line in out.splitlines())


def test_a_process_with_every_item_sends_nothing_on_a_write(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, out = run(tmp_path, capsys, "--write")
    assert (code, Server.writes) == (0, [])
    assert "absent" not in out


def test_a_second_write_sends_nothing(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    Server.reset(approved=False)
    run(tmp_path, capsys, "--write")
    Server.writes = []
    code, _ = run(tmp_path, capsys, "--write")
    assert (code, Server.writes) == (0, [])


def test_a_system_process_is_named_and_takes_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    Server.customization = "system"
    code, out = run(tmp_path, capsys, "--write")
    assert code == 2
    assert "system process Agile" in out
    assert Server.writes == []


def test_a_custom_field_is_made_and_added_to_the_feature(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    extra = (
        '[intake]\nexport_type = "CR"\nnumber_field = "Number"\nreference_field = "Ref"\n'
        '[intake.fields]\n"Number" = "Custom.FormalNumber"\n'
    )
    code, _ = run(tmp_path, capsys, "--write", extra=extra)
    assert code == 0
    assert ("make field", "FormalNumber", "Custom.FormalNumber") in Server.writes
    assert ("field", "Demo.Feature", "Custom.FormalNumber") in Server.writes


def test_a_rule_naming_another_group_reads_different_and_is_left(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    Server.reset(rule=OTHER)
    code, out = run(tmp_path, capsys, "--write")
    assert code == 1
    assert "[Demo]\\Feature Approvers" in out
    assert Server.writes == []


def test_the_other_projects_on_the_process_are_named(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _, out = run(tmp_path, capsys)
    assert out.splitlines()[0] == "Process Demo Agile, on the projects Demo, Other"


def test_a_refused_write_is_named_and_exits_2(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    Server.reset(approved=False)
    Server.refuse = True
    code, out = run(tmp_path, capsys, "--write")
    assert code == 2
    assert "refused the credential (403)" in out


def test_the_result_is_given_to_a_machine_with_json(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    Server.reset(approved=False)
    (tmp_path / "settings.toml").write_text(WORKSPACE)
    code = cli.main(["--workspace", str(tmp_path), "--json", "project", "setup"])
    body = json.loads(capsys.readouterr().out)
    assert code == 1
    assert body["process"] == "Demo Agile"
    assert body["projects"] == ["Demo", "Other"]
    assert {"Type": "Feature", "Item": "State Approved", "Result": "absent", "Detail": ""} in body[
        "rows"
    ]
    assert body["exit"] == 1


def _granted() -> dict[str, tuple[int, int, int]]:
    return {
        "d;Build Engineers": (34, 0, 34),
        "d;Configuration Management": (34, 0, 34),
        "d;bs": (16386, 0, 16386),
        "d;c": (0, 0, 16470),
    }


def test_a_group_the_project_lacks_reads_absent_and_nothing_is_sent(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, out = run(tmp_path, capsys, extra=CODE + 'tag_groups = ["Release Team"]\n')
    assert code == 1
    lines = out.splitlines()
    assert any(line.split()[:4] == ["Release", "Team", "Group", "absent"] for line in lines)
    assert any("Release Team" in line and "Member of Contributors" in line for line in lines)
    assert Server.writes == []


def test_the_write_makes_the_group_adds_it_to_contributors_and_gives_its_permissions(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    Server.acls = {TOKEN: _granted()}
    code, out = run(tmp_path, capsys, "--write", extra=CODE + 'tag_groups = ["Release Team"]\n')
    assert code == 0
    assert Server.writes == [
        ("make group", "Release Team", "The group the settings file's code.tag_groups line names"),
        ("member", "c-id", "Release Team-id"),
        ("grant", TOKEN, "d;Release Team", "34"),
    ]
    assert "absent" not in out
    Server.writes = []
    code, _ = run(tmp_path, capsys, "--write", extra=CODE + 'tag_groups = ["Release Team"]\n')
    assert (code, Server.writes) == (0, [])


def test_a_denied_permission_reads_different_and_is_kept(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    Server.acls = {TOKEN: {**_granted(), "d;Build Engineers": (2, 32, 2)}}
    code, out = run(tmp_path, capsys, "--write", extra=CODE)
    assert code == 1
    assert any(
        "Build Engineers" in line and "Create tag" in line and "different" in line
        for line in out.splitlines()
    )
    assert Server.writes == []


def test_tagging_held_by_contributors_reads_different_and_is_kept(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    Server.acls = {TOKEN: {**_granted(), "d;c": (0, 0, 16502)}}
    code, out = run(tmp_path, capsys, "--write", extra=CODE)
    assert code == 1
    assert "set it to Not set on All Repositories" in out
    assert Server.writes == []


def test_the_groups_and_permissions_are_given_to_a_machine_with_json(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    Server.acls = {TOKEN: _granted()}
    (tmp_path / "settings.toml").write_text(WORKSPACE + CODE)
    code = cli.main(["--workspace", str(tmp_path), "--json", "project", "setup"])
    body = json.loads(capsys.readouterr().out)
    assert code == 0
    assert {
        "Group": "Team Leads",
        "Item": "Member of Contributors",
        "Result": "present",
        "Detail": "",
    } in body["groups"]
    assert {
        "Repository": "Demo",
        "Holder": "Build Engineers",
        "Permission": "Create tag",
        "Result": "present",
        "Detail": "",
    } in body["permissions"]


def test_the_write_makes_the_approver_group_before_the_rule_that_names_it(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    Server.reset(rule=None)
    Server.found_groups = [g for g in Server.found_groups if g[2] != "Product Owners"]
    code, _ = run(tmp_path, capsys, "--write")
    assert code == 0
    made = Server.writes.index(
        (
            "make group",
            "Product Owners",
            "The group the settings file's work_tracking.approver_group line names",
        )
    )
    assert made < Server.writes.index(("rule", "Demo.Feature", "Approved", GROUP))
