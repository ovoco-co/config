import os

import pytest


def pytest_runtest_setup(item: pytest.Item) -> None:
    if "integration" in item.keywords and not os.environ.get("CM_TEST_WORKSPACE"):
        pytest.skip("CM_TEST_WORKSPACE names no workspace folder")
