"""The pull request pipeline: its file's pool, the pipeline on the server, and the pool's grant."""

from pathlib import Path
from typing import Any, ClassVar

import pytest

from cmkit import cli
from cmkit.ado import FILE_TRIGGER
from cmkit.pipeline import create

FILE = "trigger: none\n\npool:\n  name: Builders\n\nsteps:\n  - checkout: self\n"
WORKSPACE = (
    '[workspace]\nname = "Demo"\nnetwork = "north"\n'
    '[work_tracking]\ncollection = "http://server/DefaultCollection"\nproject = "Demo"\n'
    '[code]\nrepository = "Example"\nintegration_branch = "DevMaster"\n'
    '[policies]\nbuild = "cm-checks"\n'
)


def definition(path: str = "/cm-pipeline.yml", repository: str = "r-1") -> dict[str, Any]:
    return {
        "id": 17,
        "name": "cm-checks",
        "process": {"type": 2, "yamlFilename": path},
        "repository": {"id": repository},
    }


def test_the_pool_is_the_name_under_the_files_pool() -> None:
    assert create.pool_of(FILE) == "Builders"


def test_the_pool_is_the_value_of_a_one_line_pool() -> None:
    assert create.pool_of("pool: Builders\nsteps: []\n") == "Builders"


def test_a_pool_named_by_a_variable_is_the_variables_value() -> None:
    text = (
        "pool:\n  # the pool is the agentPool variable below\n  name: $(agentPool)\n\n"
        "variables:\n  agentPool: Builders\n"
    )
    assert create.pool_of(text) == "Builders"


def test_a_pool_named_by_a_variable_the_file_lacks_names_none() -> None:
    assert create.pool_of("pool:\n  name: $(agentPool)\n") is None


def test_a_file_with_no_pool_or_its_placeholder_names_none() -> None:
    assert create.pool_of("steps: []\n") is None
    assert create.pool_of("pool:\n  name: <agent-pool>\n") is None


def test_a_pipeline_the_project_lacks_is_absent() -> None:
    row = create.pipeline_row("cm-checks", "r-1", None)
    assert (row.part, row.result) == ("Pipeline cm-checks", create.ABSENT)


def test_a_pipeline_on_the_file_is_present_whatever_its_leading_slash() -> None:
    assert create.pipeline_row("cm-checks", "r-1", definition("cm-pipeline.yml")).result == (
        create.PRESENT
    )


def test_a_pipeline_on_the_file_the_command_names_is_present() -> None:
    found = definition("/azure-pipelines-atc.yml")
    assert create.pipeline_row("cm-checks", "r-1", found, "azure-pipelines-atc.yml").result == (
        create.PRESENT
    )


def test_a_pipeline_on_another_file_is_different_naming_both() -> None:
    row = create.pipeline_row("cm-checks", "r-1", definition("/other.yml"))
    assert (row.result, row.detail) == (
        create.DIFFERENT,
        "runs /other.yml; the kit's pipeline runs /cm-pipeline.yml",
    )


def test_a_pipeline_on_another_repository_is_different() -> None:
    row = create.pipeline_row("cm-checks", "r-1", definition(repository="r-2"))
    assert (row.result, row.detail) == (create.DIFFERENT, "runs from another repository")


def test_a_pool_granted_to_the_pipeline_or_to_every_pipeline_is_present() -> None:
    mine = {"pipelines": [{"id": 17, "authorized": True}]}
    every = {"allPipelines": {"authorized": True}, "pipelines": []}
    assert create.grant_row("Builders", 5, 17, mine).result == create.PRESENT
    assert create.grant_row("Builders", 5, 17, every).result == create.PRESENT


def test_a_pool_not_granted_is_absent() -> None:
    row = create.grant_row("Builders", 5, 17, {"pipelines": [{"id": 3, "authorized": True}]})
    assert (row.part, row.result) == ("Agent pool Builders", create.ABSENT)


def test_a_pool_the_project_lacks_is_absent_naming_it() -> None:
    row = create.grant_row("Builders", None, None, None)
    assert (row.result, row.detail) == (
        create.ABSENT,
        "the project has no agent pool Builders; add the pool to the project first",
    )


def test_a_trigger_that_reads_the_file_is_present() -> None:
    row = create.trigger_row({**definition(), "triggers": [FILE_TRIGGER]})
    assert (row.part, row.result) == ("Trigger from the file", create.PRESENT)


def test_a_pipeline_with_no_trigger_or_none_at_all_is_absent() -> None:
    assert create.trigger_row(definition()).result == create.ABSENT
    assert create.trigger_row(None).result == create.ABSENT


def test_a_trigger_of_the_pipelines_own_branches_is_different() -> None:
    own = {**FILE_TRIGGER, "settingsSourceType": 1, "branchFilters": ["+DevMaster"]}
    row = create.trigger_row({**definition(), "triggers": [own]})
    assert row.result == create.DIFFERENT
    assert "overrides" in row.detail


def test_the_file_trigger_is_added_beside_the_pipelines_other_triggers() -> None:
    scheduled = {"triggerType": "schedule"}
    found = {**definition(), "triggers": [scheduled]}
    assert create.with_file_trigger(found)["triggers"] == [scheduled, FILE_TRIGGER]
    assert found["triggers"] == [scheduled]


def test_a_file_with_no_pool_reads_different() -> None:
    row = create.grant_row(None, None, None, None)
    assert (row.part, row.result, row.detail) == (
        "Agent pool",
        create.DIFFERENT,
        "the file names no agent pool; replace <agent-pool> in it",
    )


class Server:
    """A project with the agent pool and, where the test says so, the pipeline and its grant."""

    file: ClassVar[str | None] = FILE
    made: ClassVar[dict[str, Any] | None] = None
    grants: ClassVar[list[int]] = []
    writes: ClassVar[list[tuple[Any, ...]]] = []
    read_paths: ClassVar[list[str]] = []
    named: ClassVar[list[str]] = []

    def __init__(self, collection: str, token: str) -> None:
        pass

    def repository(self, project: str, name: str) -> tuple[str, str]:
        type(self).named.append(name)
        return "r-1", "p-1"

    def file_text(self, project: str, repository: str, path: str, branch: str) -> str | None:
        type(self).read_paths.append(path)
        return self.file

    def queue_id(self, project: str, pool: str) -> int | None:
        return 5 if pool == "Builders" else None

    def build_definition(self, project: str, name: str) -> dict[str, Any] | None:
        return self.made

    def pool_grant(self, project: str, queue: int) -> dict[str, Any]:
        return {"pipelines": [{"id": i, "authorized": True} for i in self.grants]}

    def create_definition(
        self, project: str, name: str, repository: str, branch: str, queue: int, path: str
    ) -> int:
        type(self).writes.append(("pipeline", name, repository, branch, queue, path))
        type(self).made = {**definition(), "triggers": [FILE_TRIGGER]}
        return 17

    def update_definition(self, project: str, found: dict[str, Any]) -> None:
        type(self).writes.append(("trigger", found["id"], found["triggers"]))
        type(self).made = found

    def grant_pool(self, project: str, queue: int, pipeline: int) -> None:
        type(self).writes.append(("grant", queue, pipeline))
        type(self).grants = [*self.grants, pipeline]


@pytest.fixture(autouse=True)
def fake_server(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(create, "Client", Server)
    monkeypatch.setenv("CM_TOKEN", "secret-token")
    Server.file, Server.made, Server.grants, Server.writes = FILE, None, [], []
    Server.read_paths, Server.named = [], []


def run(tmp_path: Path, capsys: pytest.CaptureFixture[str], *more: str) -> tuple[int, str]:
    (tmp_path / "settings.toml").write_text(WORKSPACE)
    code = cli.main(["--workspace", str(tmp_path), "pipeline", "create", "--branch", "cm", *more])
    captured = capsys.readouterr()
    return code, captured.out + captured.err


def test_the_check_reads_the_pipeline_and_grant_absent_and_sends_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, out = run(tmp_path, capsys)
    assert code == 1
    assert "Pipeline cm-checks" in out and "Agent pool Builders" in out
    assert "Trigger from the file" in out
    assert out.count("absent") == 3
    assert Server.writes == []


def test_the_write_makes_the_pipeline_and_grants_it_the_pool(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, out = run(tmp_path, capsys, "--write")
    assert code == 0
    assert Server.writes == [
        ("pipeline", "cm-checks", "r-1", "cm", 5, "/cm-pipeline.yml"),
        ("grant", 5, 17),
    ]
    assert out.count("added") == 3


def test_a_second_write_sends_nothing(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    run(tmp_path, capsys, "--write")
    Server.writes = []
    code, out = run(tmp_path, capsys, "--write")
    assert (code, Server.writes) == (0, [])
    assert out.count("present") == 3


def test_a_pipeline_with_no_trigger_reads_absent_and_the_write_adds_it(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    Server.made, Server.grants = definition(), [17]
    code, out = run(tmp_path, capsys)
    assert (code, Server.writes) == (1, [])
    code, out = run(tmp_path, capsys, "--write")
    assert code == 0
    assert Server.writes == [("trigger", 17, [FILE_TRIGGER])]
    assert out.count("added") == 1


def test_a_pipeline_on_another_file_is_left_and_exits_1(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    Server.made, Server.grants = definition("/other.yml"), [17]
    code, out = run(tmp_path, capsys, "--write")
    # The kit leaves a pipeline on another file as it is, its trigger too.
    assert (code, Server.writes) == (1, [])
    assert "runs /other.yml" in out


def test_a_branch_without_the_file_is_named_and_exits_2(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    Server.file = None
    code, out = run(tmp_path, capsys)
    assert code == 2
    assert "Branch cm of repository Example has no cm-pipeline.yml" in out


def test_the_file_option_names_the_pipeline_file_read_and_made_on(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, _ = run(tmp_path, capsys, "--file", "azure-pipelines-atc.yml", "--write")
    assert code == 0
    assert Server.read_paths == ["/azure-pipelines-atc.yml"]
    assert Server.writes[0][-1] == "/azure-pipelines-atc.yml"


def test_a_branch_without_the_named_file_is_named_and_exits_2(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    Server.file = None
    code, out = run(tmp_path, capsys, "--file", "azure-pipelines-atc.yml")
    assert code == 2
    assert "Branch cm of repository Example has no azure-pipelines-atc.yml" in out


FURTHER = (
    '[code.repositories]\n"History" = "line-a"\n[policies.builds]\n"History" = "history-checks"\n'
)


def test_a_further_repositorys_pipeline_is_made_under_its_own_name_from_its_own_file(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "settings.toml").write_text(WORKSPACE + FURTHER)
    more = ["pipeline", "create", "--branch", "cm", "--repository", "history", "--write"]
    assert cli.main(["--workspace", str(tmp_path), *more]) == 0
    assert Server.named == ["History"]
    assert Server.writes[0] == ("pipeline", "history-checks", "r-1", "cm", 5, "/cm-pipeline.yml")


def test_a_repository_the_settings_file_lacks_is_refused_with_exit_2(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, out = run(tmp_path, capsys, "--repository", "Tools")
    assert code == 2 and "Settings file names no repository Tools" in out


def test_the_name_option_makes_and_grants_a_pipeline_of_that_name_from_the_file(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    more = ("--file", "cm-media.yml", "--name", "Demo media build", "--write")
    code, out = run(tmp_path, capsys, *more)
    assert code == 0 and "Pipeline Demo media build" in out
    assert Server.writes == [
        ("pipeline", "Demo media build", "r-1", "cm", 5, "/cm-media.yml"),
        ("grant", 5, 17),
    ]


TABLES_NO_BUILD = (
    '[workspace]\nname = "Demo"\nnetwork = "north"\n'
    '[work_tracking]\ncollection = "http://server/DefaultCollection"\nproject = "Demo"\n'
    '[code]\ndefault = "Example"\n'
    '[code.repositories."Example"]\nintegration_branch = "DevMaster"\nbuild = "cm-checks"\n'
    '[code.repositories."History"]\nintegration_branch = "main"\n'
)


def test_a_create_for_a_table_with_no_build_line_is_refused_naming_the_line(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "settings.toml").write_text(TABLES_NO_BUILD)
    more = ["pipeline", "create", "--branch", "cm", "--repository", "History"]
    assert cli.main(["--workspace", str(tmp_path), *more]) == 2
    assert "Settings file names no code.repositories.History.build" in capsys.readouterr().err
    assert Server.writes == []
