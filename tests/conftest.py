import os

import pytest


@pytest.fixture(autouse=True)
def no_workspace_variable(monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep each test from reaching a real workspace named by CM_WORKSPACE or CMDB_WORKSPACE."""
    monkeypatch.delenv("CM_WORKSPACE", raising=False)
    monkeypatch.delenv("CMDB_WORKSPACE", raising=False)


def pytest_runtest_setup(item: pytest.Item) -> None:
    # an integration test fails without its workspace, so a run cannot pass with it left out
    if "integration" in item.keywords and not os.environ.get("CM_TEST_WORKSPACE"):
        pytest.fail("CM_TEST_WORKSPACE is not set; it names the test area's workspace folder")
