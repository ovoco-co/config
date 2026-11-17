"""The build's decisions file comes from the repository's integration branch."""

from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast

from cmkit import settings as settings_module
from cmkit.governance import settle
from cmkit.pipeline import template


def found() -> settings_module.Settings:
    return cast(
        settings_module.Settings,
        SimpleNamespace(project="CM-System", repository="Data-Viewer", integration_branch="Dev"),
    )


def test_the_file_comes_from_the_integration_branch(tmp_path: Path) -> None:
    asked: list[tuple[str, ...]] = []

    def read(project: str, repository: str, path: str, branch: str) -> str | None:
        asked.append((project, repository, path, branch))
        return '{"branch": "Dev"}'

    said = settle.take(found(), tmp_path, read)
    assert asked == [("CM-System", "Data-Viewer", "/cm-decisions.json", "Dev")]
    assert (tmp_path / "cm-decisions.json").read_text(encoding="utf-8") == '{"branch": "Dev"}'
    assert said == "Took cm-decisions.json from Dev of Data-Viewer"


def test_a_branch_with_no_file_leaves_none(tmp_path: Path) -> None:
    (tmp_path / "cm-decisions.json").write_text("{}", encoding="utf-8")
    said = settle.take(found(), tmp_path, lambda *_: None)
    assert not (tmp_path / "cm-decisions.json").exists()
    assert said == "Dev of Data-Viewer has no cm-decisions.json"


def test_the_stage_takes_the_file_before_the_gate() -> None:
    text = template.compliance()
    assert "Build.SourcesDirectory)\\\\cm-decisions.json" not in text
    assert "copy /Y" not in text
    took = text.index("cm pipeline decisions")
    assert took < text.index("cm pipeline gate")
    step: Any = text[took : text.index("cm pipeline gate")]
    assert "CM_TOKEN: $(cm-token)" in step
    assert "eq(variables['System.PullRequest.PullRequestId'], '')" in step
