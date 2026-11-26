import os

import pytest


@pytest.fixture(autouse=True)
def no_workspace_variable(monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep each test from reaching a real workspace named by CM_WORKSPACE or CMDB_WORKSPACE."""
    monkeypatch.delenv("CM_WORKSPACE", raising=False)
    monkeypatch.delenv("CMDB_WORKSPACE", raising=False)


@pytest.fixture
def kit_alone(monkeypatch: pytest.MonkeyPatch) -> None:
    """Hide every other installed package's modules, as on a computer with cm-kit alone."""
    from importlib import metadata

    def own(group: str | None = None) -> metadata.EntryPoints:
        found = metadata.entry_points() if group is None else metadata.entry_points(group=group)
        return metadata.EntryPoints(
            entry for entry in found if entry.dist is None or entry.dist.name == "cm-kit"
        )

    monkeypatch.setattr("cmkit.extensions.entry_points", own)


def pytest_runtest_setup(item: pytest.Item) -> None:
    # an integration test fails without its workspace, so a run cannot pass with it left out
    if "integration" in item.keywords and not os.environ.get("CM_TEST_WORKSPACE"):
        pytest.fail("CM_TEST_WORKSPACE is not set; it names the test area's workspace folder")
