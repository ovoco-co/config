"""How the kit signs in: a personal access token, Entra ID through the Azure CLI, the pipeline's."""

from collections.abc import Iterator
from pathlib import Path

import pytest

from cmkit import settings, signin


@pytest.fixture(autouse=True)
def no_entra_token_kept() -> Iterator[None]:
    signin._ENTRA.clear()
    yield
    signin._ENTRA.clear()


def test_a_personal_access_token_comes_from_its_variable_and_is_basic() -> None:
    assert signin.token("pat", "CM_TOKEN", {"CM_TOKEN": "abc"}) == "abc"
    assert not signin.bearer("pat")
    assert signin.git_header("pat", "abc") == "Authorization: Basic OmFiYw=="


def test_the_pipeline_s_token_is_its_access_token_and_bearer() -> None:
    assert signin.token("pipeline", "CM_TOKEN", {"SYSTEM_ACCESSTOKEN": "job"}) == "job"
    assert signin.token("pipeline", "CM_TOKEN", {}) is None
    assert signin.git_header("pipeline", "job") == "Authorization: Bearer job"


def test_an_entra_token_is_asked_of_the_azure_cli_once() -> None:
    asked: list[list[str]] = []

    def az(arguments: list[str]) -> str:
        asked.append(arguments)
        return "eyJ.token"

    assert signin.token("entra", "CM_TOKEN", {}, run=az) == "eyJ.token"
    assert signin.token("entra", "CM_TOKEN", {}, run=az) == "eyJ.token"
    assert len(asked) == 1 and signin.RESOURCE in asked[0]
    assert signin.bearer("entra")


def test_no_entra_token_says_to_sign_in() -> None:
    assert signin.token("entra", "CM_TOKEN", {}, run=lambda _: None) is None
    assert "az login" in signin.missing("entra", "CM_TOKEN")
    assert "SYSTEM_ACCESSTOKEN" in signin.missing("pipeline", "CM_TOKEN")
    assert "CM_TOKEN is not set" in signin.missing("pat", "CM_TOKEN")


APP = """format = 2
[workspace]
name = "app"
network = "local"
[work_tracking]
collection = "https://dev.azure.com/example"
auth = "{auth}"
[settings]
repository = "app"
[repositories.app]
project = "P"
integration_branch = "develop"
"""


def test_the_settings_name_how_to_sign_in(tmp_path: Path) -> None:
    found = settings.parse_app(APP.format(auth="entra"), tmp_path / "settings.toml")
    assert found.auth == "entra"
    with pytest.raises(settings.BadSettingsFile, match="one of pat, entra, pipeline"):
        settings.parse_app(APP.format(auth="password"), tmp_path / "settings.toml")
