"""Reads a repository's own settings file from the evaluation server, as the joined settings do."""

import os
from pathlib import Path

import pytest

from cmkit import ado, settings

pytestmark = pytest.mark.integration


@pytest.fixture
def client() -> ado.Client:
    found = settings.load(Path(os.environ["CM_TEST_WORKSPACE"]))
    collection, _ = found.require_work_tracking()
    return ado.Client(collection, os.environ[found.token_variable])


def test_a_repositorys_file_is_read_from_its_integration_branch(client: ado.Client) -> None:
    text = client.file_text(
        "CM-System", "Data-Viewer", "/" + settings.REPOSITORY_FILE, "Data-Viewer-Dev"
    )
    assert text is not None
    assert "[branch_policies." in text


def test_a_repository_with_no_file_reads_none(client: ado.Client) -> None:
    assert (
        client.file_text("CM-System", "CM-System", "/" + settings.REPOSITORY_FILE, "DevMaster")
        is None
    )
