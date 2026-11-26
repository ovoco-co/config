"""The project's groups and repository permissions: what the settings file needs, and the writes."""

from pathlib import Path
from typing import Any

from cmkit import settings
from cmkit.project import access
from cmkit.project.access import Entry, Group, Groups, Need, Repository

BASE = (
    '[workspace]\nname = "Demo"\nnetwork = "office"\n'
    '[work_tracking]\ncollection = "http://server/Collection"\nproject = "Demo"\n'
    '[code]\nrepository = "Demo"\nintegration_branch = "develop"\n'
)
SID = "S-1-9-1-2-3-4-5"
CONTRIBUTORS = Group("c-id", "d;contributors", "Contributors")


def _settings(tmp_path: Path, extra: str = "") -> settings.Settings:
    (tmp_path / "settings.toml").write_text(BASE + extra)
    return settings.load(tmp_path)


def _groups(*found: Group) -> Groups:
    return Groups("scope-id", SID, (CONTRIBUTORS, *found))


def _member(name: str) -> Group:
    return Group(f"{name}-id", f"d;{name}", name, (CONTRIBUTORS.descriptor,))


def _all_members(tmp_path: Path) -> Groups:
    return _groups(*(_member(w.name) for w in access.wanted_groups(_settings(tmp_path))))


def test_the_groups_wanted_are_the_ones_the_settings_lines_name(tmp_path: Path) -> None:
    found = _settings(
        tmp_path,
        'tag_groups = ["Release Team", "team leads"]\n'
        '[policies]\nbuild = "PR"\n'
        '[[policies.required_reviewers]]\ngroup = "[Demo]\\\\DBA"\n'
        '[[policies.required_reviewers]]\ngroup = "Project Leads"\n',
    )
    assert [(w.name, w.line) for w in access.wanted_groups(found)] == [
        ("Product Owners", "work_tracking.approver_group"),
        ("Team Leads", "code.team_lead_group"),
        ("Project Leads", "code.project_lead_group"),
        ("DBA", "policies.required_reviewers"),
        ("Release Team", "code.tag_groups"),
    ]


def test_a_group_the_project_has_in_contributors_reads_present(tmp_path: Path) -> None:
    rows = access.compare_groups(access.wanted_groups(_settings(tmp_path)), _all_members(tmp_path))
    assert {r.result for r in rows} == {"present"}
    assert [(r.subject, r.item) for r in rows[:2]] == [
        ("Product Owners", "Group"),
        ("Product Owners", "Member of Contributors"),
    ]


def test_a_group_named_in_other_capital_letters_reads_present(tmp_path: Path) -> None:
    wanted = [access.Wanted("product owners", "work_tracking.approver_group")]
    rows = access.compare_groups(wanted, _groups(_member("Product Owners")))
    assert [r.result for r in rows] == ["present", "present"]


def test_a_group_the_project_lacks_reads_absent_with_its_membership(tmp_path: Path) -> None:
    wanted = [access.Wanted("Release Team", "code.tag_groups")]
    rows = access.compare_groups(wanted, _groups())
    assert [(r.item, r.result, r.addable) for r in rows] == [
        ("Group", "absent", True),
        ("Member of Contributors", "absent", True),
    ]
    assert rows[0].detail == "the kit makes it"


def test_a_group_outside_contributors_reads_its_membership_absent() -> None:
    wanted = [access.Wanted("DBA", "policies.required_reviewers")]
    rows = access.compare_groups(wanted, _groups(Group("dba-id", "d;dba", "DBA")))
    assert [(r.item, r.result) for r in rows] == [
        ("Group", "present"),
        ("Member of Contributors", "absent"),
    ]


class Writer:
    """A stand-in for the server that records the group writes."""

    def __init__(self) -> None:
        self.sent: list[tuple[Any, ...]] = []

    def make_group(self, scope: str, descriptor: str, name: str, description: str) -> str:
        self.sent.append(("make", scope, descriptor, name, description))
        return f"{name}-new"

    def add_member(self, group: str, member: str) -> None:
        self.sent.append(("member", group, member))

    def grant(self, token: str, descriptor: str, bits: int) -> None:
        self.sent.append(("grant", token, descriptor, bits))


def test_the_writes_make_a_group_in_the_projects_scope_then_add_it_to_contributors() -> None:
    wanted = [access.Wanted("Release Team", "code.tag_groups")]
    groups = _groups()
    rows = access.compare_groups(wanted, groups)
    writer = Writer()
    numbers = iter([11, 22, 33, 44])
    done = access.apply_groups(rows, wanted, groups, writer, lambda: next(numbers))
    assert writer.sent == [
        (
            "make",
            "scope-id",
            f"Microsoft.TeamFoundation.Identity;{SID}-1-11-22-33-44",
            "Release Team",
            "The group the settings file's code.tag_groups line names",
        ),
        ("member", "c-id", "Release Team-new"),
    ]
    assert done == rows


def test_the_writes_add_only_the_missing_membership() -> None:
    wanted = [access.Wanted("DBA", "policies.required_reviewers")]
    groups = _groups(Group("dba-id", "d;dba", "DBA"))
    writer = Writer()
    access.apply_groups(access.compare_groups(wanted, groups), wanted, groups, writer, lambda: 1)
    assert writer.sent == [("member", "c-id", "dba-id")]


def test_no_group_write_is_sent_where_each_reads_present(tmp_path: Path) -> None:
    found = _all_members(tmp_path)
    wanted = access.wanted_groups(_settings(tmp_path))
    writer = Writer()
    assert access.apply_groups(access.compare_groups(wanted, found), wanted, found, writer) == []
    assert writer.sent == []


TOKEN = "repoV2/p/r"


def _repository(entries: dict[str, Entry], names: dict[str, str] | None = None) -> Repository:
    return Repository("Demo", TOKEN, entries, names or {})


def test_a_permission_the_holder_has_reads_present() -> None:
    needs = [Need("Build Engineers", "d;be", access.READ | access.CREATE_TAG)]
    rows = access.compare_permissions(needs, [], [_repository({"d;be": Entry(34, 0, 34)})])
    assert [(r.subject, r.holder, r.item, r.result) for r in rows] == [
        ("Demo", "Build Engineers", "Read", "present"),
        ("Demo", "Build Engineers", "Create tag", "present"),
    ]


def test_a_permission_the_holder_takes_from_a_group_reads_present() -> None:
    needs = [Need("Build Engineers", "d;be", access.READ)]
    rows = access.compare_permissions(needs, [], [_repository({"d;be": Entry(0, 0, 16470)})])
    assert [r.result for r in rows] == ["present"]


def test_a_missing_permission_reads_absent_and_is_granted_with_the_others_kept() -> None:
    needs = [Need("Build Engineers", "d;be", access.READ | access.CREATE_TAG)]
    rows = access.compare_permissions(needs, [], [_repository({"d;be": Entry(2, 0, 2)})])
    assert [(r.item, r.result, r.addable) for r in rows] == [
        ("Read", "present", False),
        ("Create tag", "absent", True),
    ]
    writer = Writer()
    assert access.apply_permissions(rows, writer) == [rows[1]]
    assert writer.sent == [("grant", TOKEN, "d;be", access.CREATE_TAG)]


def test_the_writes_give_a_holder_its_missing_permissions_in_one_call() -> None:
    needs = [Need("Build Engineers", "d;be", access.READ | access.CREATE_TAG)]
    rows = access.compare_permissions(needs, [], [_repository({})])
    writer = Writer()
    access.apply_permissions(rows, writer)
    assert writer.sent == [("grant", TOKEN, "d;be", access.READ | access.CREATE_TAG)]


def test_a_denied_permission_reads_different_and_is_kept() -> None:
    needs = [Need("Build Engineers", "d;be", access.CREATE_TAG)]
    rows = access.compare_permissions(needs, [], [_repository({"d;be": Entry(0, 32, 0)})])
    assert [(r.result, r.detail, r.addable) for r in rows] == [
        ("different", "denied on the repository", False)
    ]
    writer = Writer()
    assert access.apply_permissions(rows, writer) == []
    assert writer.sent == []


def test_a_group_not_made_yet_reads_its_permissions_absent_and_not_given() -> None:
    rows = access.compare_permissions(
        [Need("Release Team", None, access.READ)], [], [_repository({})]
    )
    assert [(r.result, r.detail, r.addable) for r in rows] == [
        ("absent", "the kit gives it once the group is made", False)
    ]


def test_tagging_held_by_a_group_the_team_keeps_it_from_reads_different() -> None:
    kept = [
        Need("Contributors", "d;c", access.CREATE_TAG),
        Need("Readers", "d;r", access.CREATE_TAG),
    ]
    entries = {"d;c": Entry(0, 0, 16502), "d;r": Entry(0, 0, 2)}
    rows = access.compare_permissions([], kept, [_repository(entries)])
    assert [(r.holder, r.item, r.result, r.detail) for r in rows] == [
        (
            "Contributors",
            "Create tag",
            "different",
            "set it to Not set on All Repositories, where the project's level gives it",
        )
    ]


def test_force_push_held_by_a_holder_other_than_the_servers_own_reads_different() -> None:
    entries = {
        "d;a": Entry(8, 0, 10),
        "d;pca": Entry(0, 0, 32767),
        "d;psa": Entry(0, 0, 32767),
        "d;r": Entry(0, 0, 2),
    }
    names = {
        "d;a": "cm-lead",
        "d;pca": "[Collection]\\Project Collection Administrators",
        "d;psa": "[Collection]\\Project Collection Service Accounts",
        "d;r": "[Demo]\\Readers",
    }
    rows = access.compare_permissions([], [], [_repository(entries, names)])
    assert [(r.holder, r.item, r.result) for r in rows] == [("cm-lead", "Force push", "different")]


def test_each_repository_has_its_own_rows() -> None:
    needs = [Need("Build Engineers", "d;be", access.READ)]
    repositories = [
        Repository("Demo", "repoV2/p/1", {"d;be": Entry(2, 0, 2)}, {}),
        Repository("Further", "repoV2/p/2", {}, {}),
    ]
    rows = access.compare_permissions(needs, [], repositories)
    assert [(r.subject, r.result) for r in rows] == [("Demo", "present"), ("Further", "absent")]


def test_the_needs_are_the_tag_groups_the_build_service_and_contributors(tmp_path: Path) -> None:
    found = _settings(tmp_path)
    groups = _groups(_member("Build Engineers"), _member("Project Administrators"))
    needs, kept = access.permission_needs(
        found, groups, ("Demo Build Service (Collection)", "d;bs")
    )
    assert [(n.holder, n.descriptor, n.bits) for n in needs] == [
        ("Build Engineers", "d;Build Engineers", access.READ | access.CREATE_TAG),
        ("Configuration Management", None, access.READ | access.CREATE_TAG),
        ("Demo Build Service (Collection)", "d;bs", access.READ | access.PULL_REQUESTS),
        (
            "Contributors",
            "d;contributors",
            access.READ | access.CONTRIBUTE | access.CREATE_BRANCH | access.PULL_REQUESTS,
        ),
    ]
    assert [(k.holder, k.descriptor) for k in kept] == [
        ("Contributors", "d;contributors"),
        ("Project Administrators", "d;Project Administrators"),
        ("Demo Build Service (Collection)", "d;bs"),
    ]


def test_the_marked_rows_read_added_for_each_row_written(tmp_path: Path) -> None:
    rows = access.compare_groups([access.Wanted("Release Team", "code.tag_groups")], _groups())
    marked = access.mark(rows, rows[:1])
    assert [r.result for r in marked] == ["added", "absent"]


class Reader:
    """A stand-in for the server's group, identity, and permission reads."""

    def __init__(self) -> None:
        self.acls: list[tuple[str, list[str] | None]] = []

    def project_scope(self, project: str) -> tuple[str, str]:
        return "scope-id", SID

    def groups(self, scope: str) -> list[tuple[str, str, str, tuple[str, ...]]]:
        return [
            ("c-id", "d;contributors", "Contributors", ()),
            ("be-id", "d;be", "Build Engineers", ()),
        ]

    def identity_descriptor(self, name: str) -> str | None:
        return "d;bs" if name == "Demo Build Service (Collection)" else None

    def repository(self, project: str, name: str) -> tuple[str, str]:
        return f"{name}-id", "p"

    def acl(
        self, token: str, descriptors: list[str] | None = None
    ) -> dict[str, tuple[int, int, int]]:
        self.acls.append((token, descriptors))
        if token == "repoV2/p":
            return {"d;contributors": (16502, 0, 16502), "d;user": (8, 0, 8)}
        if descriptors:
            return {d: (0, 0, 0) for d in descriptors} | {"d;be": (34, 0, 34)}
        return {"d;contributors": (0, 0, 16470)}

    def descriptor_names(self, descriptors: list[str]) -> dict[str, str]:
        return {d: f"name of {d}" for d in descriptors}


def test_the_read_gives_the_projects_groups_in_its_scope() -> None:
    groups = access.read_groups(Reader(), "Demo")
    assert (groups.scope, groups.sid) == ("scope-id", SID)
    assert groups.named("build engineers") == Group("be-id", "d;be", "Build Engineers")


def test_the_build_service_is_the_projects_user_in_the_collection(tmp_path: Path) -> None:
    assert access.build_service(_settings(tmp_path), Reader()) == (
        "Demo Build Service (Collection)",
        "d;bs",
    )


def test_the_repository_read_lays_the_repositorys_entries_over_the_projects(
    tmp_path: Path,
) -> None:
    reader = Reader()
    found = _settings(tmp_path, '[code.repositories]\nFurther = "main"\n')
    needs = [Need("Build Engineers", "d;be", access.READ), Need("Release Team", None, 2)]
    repositories = access.read_repositories(found, needs, reader)
    assert [(r.name, r.token) for r in repositories] == [
        ("Demo", "repoV2/p/Demo-id"),
        ("Further", "repoV2/p/Further-id"),
    ]
    first = repositories[0]
    assert first.entries == {
        "d;contributors": Entry(0, 0, 16470),
        "d;user": Entry(8, 0, 8),
        "d;be": Entry(34, 0, 34),
    }
    assert first.names["d;user"] == "name of d;user"
    assert reader.acls[:3] == [
        ("repoV2/p/Demo-id", None),
        ("repoV2/p", None),
        ("repoV2/p/Demo-id", ["d;be"]),
    ]
    assert first.own == {"d;contributors": 0}


def test_a_right_the_repository_gives_is_set_on_the_repository() -> None:
    entries = {"d;a": Entry(8, 0, 10), "d;c": Entry(0, 0, 16502)}
    repository = Repository("Demo", TOKEN, entries, {"d;a": "cm-lead"}, {"d;a": 8, "d;c": 0})
    rows = access.compare_permissions(
        [], [Need("Contributors", "d;c", access.CREATE_TAG)], [repository]
    )
    assert [(r.holder, r.detail) for r in rows] == [
        (
            "Contributors",
            "set it to Not set on All Repositories, where the project's level gives it",
        ),
        ("cm-lead", "set it to Not set on the repository, which gives it"),
    ]


def test_a_holder_of_a_right_that_bypasses_the_policies_is_listed_as_held() -> None:
    entries = {
        "d;a": Entry(128, 0, 130),
        "d;b": Entry(0, 0, 32768 + 128 + 2),
        "d;pca": Entry(0, 0, 65535),
        "d;r": Entry(0, 0, 2),
    }
    names = {
        "d;a": "cm-lead",
        "d;b": "[Demo]\\Build Engineers",
        "d;pca": "[Collection]\\Project Collection Administrators",
        "d;r": "[Demo]\\Readers",
    }
    rows = access.compare_permissions(
        [], [], [Repository("Demo", TOKEN, entries, names, {"d;a": 128})]
    )
    assert [(r.holder, r.item, r.result, r.detail) for r in rows] == [
        ("cm-lead", "Bypass policies when pushing", "held", access.ON_REPOSITORY),
        ("[Demo]\\Build Engineers", "Bypass policies when pushing", "held", access.ON_PROJECT),
        (
            "[Demo]\\Build Engineers",
            "Bypass policies when completing pull requests",
            "held",
            access.ON_PROJECT,
        ),
    ]
