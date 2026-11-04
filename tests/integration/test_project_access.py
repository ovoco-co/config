"""The groups and permissions on the test project: a group read absent, made, and dropped."""

import os
import re
import time
import urllib.parse
from collections.abc import Iterator
from pathlib import Path

import pytest

from cmkit import settings as settings_module
from cmkit.ado import GIT_SECURITY, Client
from cmkit.project import access, setup
from tests.integration.test_unit_test_audit import API, call

pytestmark = pytest.mark.integration


@pytest.fixture
def made(tmp_path: Path) -> Iterator[tuple[settings_module.Settings, Client, str]]:
    source = Path(os.environ["CM_TEST_WORKSPACE"]) / "settings.toml"
    group = f"Setup Test {time.strftime('%Y%m%d%H%M%S')}"
    text = re.sub(r"\n\[code\]\n", f'\n[code]\ntag_groups = ["{group}"]\n', source.read_text())
    (tmp_path / "settings.toml").write_text(text)
    found = settings_module.load(tmp_path)
    token = os.environ[found.token_variable]
    client = Client(found.require_work_tracking()[0], token)
    yield found, client, group
    drop(found, client, token, group)


def drop(found: settings_module.Settings, client: Client, token: str, group: str) -> None:
    """Take the group's entries off the repositories, then delete the group."""
    groups = access.read_groups(client, found.require_work_tracking()[1])
    made = groups.named(group)
    if made is None:
        return
    descriptor = urllib.parse.quote(made.descriptor, safe="")
    for name, _ in found.repositories():
        repository_id, project_id = client.repository(found.require_work_tracking()[1], name)
        call(
            "DELETE",
            f"{found.require_work_tracking()[0]}/_apis/accesscontrolentries/{GIT_SECURITY}"
            f"?token=repoV2/{project_id}/{repository_id}&descriptors={descriptor}&{API}",
            token,
        )
    call("DELETE", f"{found.require_work_tracking()[0]}/_apis/groups/{descriptor}?{API}", token)


def results(rows: list[access.Row], subject_or_holder: str) -> dict[tuple[str, str], str]:
    return {
        (r.subject, r.item): r.result for r in rows if subject_or_holder in (r.subject, r.holder)
    }


def test_a_group_reads_absent_is_made_with_its_permissions_and_then_reads_present(
    made: tuple[settings_module.Settings, Client, str],
) -> None:
    found, client, group = made
    repositories = [name for name, _ in found.repositories()]
    assert len(repositories) > 1
    groups, permissions = setup.check_access(found, client, False)
    assert results(groups, group) == {
        (group, "Group"): "absent",
        (group, access.MEMBERSHIP): "absent",
    }
    assert set(results(permissions, group).values()) == {"absent"}
    assert access.read_groups(client, found.require_work_tracking()[1]).named(group) is None
    groups, permissions = setup.check_access(found, client, True)
    assert set(results(groups, group).values()) == {"added"}
    assert results(permissions, group) == {
        **{(name, "Read"): "present" for name in repositories},
        **{(name, "Create tag"): "added" for name in repositories},
    }
    groups, permissions = setup.check_access(found, client, True)
    assert set(results(groups, group).values()) == {"present"}
    assert set(results(permissions, group).values()) == {"present"}
    assert "added" not in {r.result for r in [*groups, *permissions]}
    service = access.build_service(found, client)[0]
    assert set(results(permissions, service).values()) == {"present"}


def test_a_denied_permission_reads_different_and_stays_denied(
    made: tuple[settings_module.Settings, Client, str],
) -> None:
    found, client, group = made
    setup.check_access(found, client, True)
    made_group = access.read_groups(client, found.require_work_tracking()[1]).named(group)
    assert made_group is not None
    repository_id, project_id = client.repository(
        found.require_work_tracking()[1], found.require_repository()
    )
    token = f"repoV2/{project_id}/{repository_id}"
    body = {
        "token": token,
        "merge": True,
        "accessControlEntries": [
            {"descriptor": made_group.descriptor, "allow": 0, "deny": access.CREATE_TAG}
        ],
    }
    secret = os.environ[found.token_variable]
    call(
        "POST",
        f"{found.require_work_tracking()[0]}/_apis/accesscontrolentries/{GIT_SECURITY}?{API}",
        secret,
        body,
    )
    _, permissions = setup.check_access(found, client, True)
    row = next(
        r
        for r in permissions
        if r.holder == group and r.subject == found.require_repository() and r.item == "Create tag"
    )
    assert (row.result, row.detail) == ("different", "denied on the repository")
    entry = client.acl(token, [made_group.descriptor])[made_group.descriptor]
    assert entry[1] & access.CREATE_TAG
