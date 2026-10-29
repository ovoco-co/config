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
        return GROUP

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
