"""A repository may be in another collection than the app's, with a token of its own."""

from pathlib import Path

import pytest

from cmkit import settings

APP = """format = 2

[workspace]
name = "app"
network = "local"

[work_tracking]
collection = "https://ado.example/Main"
token_variable = "CM_TOKEN"

[settings]
repository = "app"

[repositories.app]
project = "Payments"
integration_branch = "develop"

[repositories.billing]
project = "Partner"
integration_branch = "main"
collection = "https://ado.example/Partner"
token_variable = "CM_PARTNER_TOKEN"
"""


def test_a_repository_s_own_collection_and_token(tmp_path: Path) -> None:
    found = settings.parse_app(APP, tmp_path / "settings.toml")
    assert found.server_of("billing") == ("https://ado.example/Partner", "CM_PARTNER_TOKEN")
    assert found.server_of("BILLING") == ("https://ado.example/Partner", "CM_PARTNER_TOKEN")


def test_a_repository_with_none_has_the_app_s(tmp_path: Path) -> None:
    found = settings.parse_app(APP, tmp_path / "settings.toml")
    assert found.server_of("app") == ("https://ado.example/Main", "CM_TOKEN")
    assert found.server_of() == ("https://ado.example/Main", "CM_TOKEN")


def test_no_collection_anywhere_is_named(tmp_path: Path) -> None:
    body = APP.replace('collection = "https://ado.example/Main"\n', "")
    found = settings.parse_app(body, tmp_path / "settings.toml")
    with pytest.raises(settings.SettingMissing, match="work_tracking.collection"):
        found.server_of("app")


def test_the_app_s_file_alone_names_each_repository_s_server() -> None:
    app = {
        "repositories": {
            "billing": {"collection": "https://ado.example/Partner", "token_variable": "P"},
            "app": {},
        }
    }
    server = settings.entry_server(app, ("https://ado.example/Main", "CM_TOKEN"))
    assert server("Billing") == ("https://ado.example/Partner", "P")
    assert server("app") == ("https://ado.example/Main", "CM_TOKEN")
    assert server("unlisted") == ("https://ado.example/Main", "CM_TOKEN")
