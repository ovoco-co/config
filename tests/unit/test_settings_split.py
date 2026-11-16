import tomllib
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest

from cmkit import settings, settings_split

SINGLE = """[workspace]
name = "CM System"
network = "office"

[work_tracking]
collection = "http://server/DefaultCollection"
project = "CM-System"
approvers = ["Product Owners"]

[code]
default = "Data-Viewer"

[code.repositories."Data-Viewer"]
integration_branch = "Data-Viewer-Dev"
release_branches = ["release/*"]
protected_branches = ["test"]
build = "Data-Viewer build"
clone = "C:/cm/projects/Data-Viewer"

[code.repositories."Route-Planner"]
integration_branch = "Route-Planner-Dev"
release_branch = "main"
approvers = ["Route Leads"]
atc = false

[atc]
requirements = "requirements"
evidence_store = "C:/cm/evidence"

[branching]
work_item_in_branch = "(\\\\d+)"

[svd]
title = "Software Version Description"

[warehouse]
server = "sql"
cm_database = "CM"
certificate = "C:/cm/certs/server.cer"

[[policies.required_reviewers]]
group = "Configuration Management"

[manual]
kit-env = "C:/cm/env/kit-env"
"""


def _files(found: settings_split.Split) -> dict[str, dict[str, Any]]:
    return {name: tomllib.loads(text) for name, text in found.repositories.items()}


def test_the_apps_file_lists_each_repository_with_its_project_and_branch() -> None:
    app = tomllib.loads(settings_split.split(SINGLE).app)
    assert app["repositories"]["Data-Viewer"]["project"] == "CM-System"
    assert app["repositories"]["Route-Planner"]["integration_branch"] == "Route-Planner-Dev"
    assert app["settings"] == {"repository": "CM-Settings"}


def test_the_apps_file_keeps_each_repositorys_lines_inline_until_it_moves() -> None:
    app = tomllib.loads(settings_split.split(SINGLE).app)
    assert app["repositories"]["Route-Planner"]["release_branch"] == "main"
    assert app["repositories"]["Data-Viewer"]["build"] == "Data-Viewer build"


def test_the_apps_file_has_no_repository_or_local_line() -> None:
    app = tomllib.loads(settings_split.split(SINGLE).app)
    assert "project" not in app["work_tracking"]
    assert "approvers" not in app["work_tracking"]
    assert "repositories" not in app["code"]
    assert "requirements" not in app["atc"]
    assert "manual" not in app
    assert "branching" not in app
    assert "certificate" not in app["warehouse"]
    assert app["svd"] == {"title": "Software Version Description"}


def test_the_local_file_has_the_clones_the_manual_and_the_certificate() -> None:
    local = tomllib.loads(settings_split.split(SINGLE).local)
    assert local == {
        "format": 1,
        "clones": {"Data-Viewer": "C:/cm/projects/Data-Viewer"},
        "manual": {"kit-env": "C:/cm/env/kit-env"},
        "warehouse": {"certificate": "C:/cm/certs/server.cer"},
    }


def test_each_repository_file_has_its_own_lines() -> None:
    files = _files(settings_split.split(SINGLE))
    assert files["Data-Viewer"]["repository"]["build"] == "Data-Viewer build"
    assert files["Data-Viewer"]["repository"]["approvers"] == ["Product Owners"]
    assert files["Data-Viewer"]["branching"]["release_branches"] == ["release/*"]
    assert files["Data-Viewer"]["atc"] == {"requirements": "requirements"}
    assert files["Route-Planner"]["repository"]["approvers"] == ["Route Leads"]
    assert files["Route-Planner"]["atc"] == {"runs": False}


def test_each_repository_file_has_draft_policies_for_its_branches() -> None:
    files = _files(settings_split.split(SINGLE))
    assert list(files["Data-Viewer"]["branch_policies"]) == [
        "Data-Viewer-Dev",
        "release/*",
        "feature/*",
    ]
    assert list(files["Route-Planner"]["branch_policies"]) == [
        "Route-Planner-Dev",
        "main",
        "feature/*",
    ]
    assert files["Data-Viewer"]["branch_policies"]["feature/*"]["owner"] == settings.DRAFT


def test_one_repository_alone_is_written_with_repository() -> None:
    found = settings_split.split(SINGLE, "route-planner")
    assert list(found.repositories) == ["Route-Planner"]


def test_a_repository_the_file_lacks_is_refused() -> None:
    with pytest.raises(settings_split.SplitRefused, match="names no repository Other"):
        settings_split.split(SINGLE, "Other")


def test_the_apps_file_is_refused() -> None:
    app = settings_split.split(SINGLE).app
    with pytest.raises(settings_split.SplitRefused, match="already the app's file"):
        settings_split.split(app)


def test_the_pull_requests_name_the_settings_repository_and_each_repository() -> None:
    found = settings_split.split(SINGLE)
    assert found.pull_requests[0].startswith("CM-Settings:")
    assert any(
        p.startswith("Data-Viewer: add cm-repository.toml on Data-Viewer-Dev")
        for p in found.pull_requests
    )


def test_the_three_files_join_to_the_single_files_settings(tmp_path: Path) -> None:
    found = settings_split.split(SINGLE)
    files: dict[str, dict[str, Any] | None] = dict(_files(found))
    data = settings.joined(tomllib.loads(found.app), tomllib.loads(found.local), files)
    before = settings.parse(SINGLE, tmp_path / "settings.toml")
    after = settings.parse_data(data, tmp_path / "settings.toml")
    assert after.repositories() == before.repositories()
    for name in before.repository_lines:
        assert replace(after.repository_lines[name], approvers=()) == replace(
            before.repository_lines[name], approvers=()
        )
        assert after.as_code(name).approvers == before.as_code(name).approvers
    assert after.project == before.project
    assert after.manual == before.manual
    assert after.warehouse_certificate == before.warehouse_certificate
    assert after.atc_requirements == before.atc_requirements
    assert after.branching.work_item_in_branch == before.branching.work_item_in_branch
    assert after.policies is not None and before.policies is not None
    assert after.policies.build_of("Data-Viewer") == before.policies.build_of("Data-Viewer")
    assert after.policies.required_reviewers == before.policies.required_reviewers


def test_the_earlier_form_of_one_repository_splits(tmp_path: Path) -> None:
    single = (
        '[workspace]\nname = "A"\nnetwork = "b"\n\n[work_tracking]\nproject = "P"\n\n'
        '[code]\nrepository = "R"\nintegration_branch = "main"\n\n[policies]\nbuild = "R build"\n'
    )
    found = settings_split.split(single)
    assert tomllib.loads(found.repositories["R"])["repository"]["build"] == "R build"


def test_a_real_run_repeated_writes_the_same_text() -> None:
    assert settings_split.split(SINGLE) == settings_split.split(SINGLE)
