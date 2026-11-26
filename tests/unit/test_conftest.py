import pytest

from tests import conftest


class IntegrationItem:
    keywords = {"integration": True}


def test_unset_workspace_fails(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("CM_TEST_WORKSPACE", raising=False)
    with pytest.raises(pytest.fail.Exception, match="CM_TEST_WORKSPACE is not set"):
        conftest.pytest_runtest_setup(IntegrationItem())  # type: ignore[arg-type]
