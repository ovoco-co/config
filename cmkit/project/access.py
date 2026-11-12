"""Compare the project's groups and repository permissions with the settings file, and add them."""

import secrets
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from typing import Protocol

from cmkit import settings as settings_module

__all__ = [
    "Entry",
    "Group",
    "Groups",
    "Need",
    "Repository",
    "Row",
    "Wanted",
    "apply_groups",
    "apply_permissions",
    "build_service",
    "compare_groups",
    "compare_permissions",
    "mark",
    "permission_needs",
    "read_groups",
    "read_repositories",
    "short",
    "wanted_groups",
]

READ, CONTRIBUTE, FORCE_PUSH, CREATE_BRANCH, CREATE_TAG = 2, 4, 8, 16, 32
PULL_REQUESTS = 16384
BYPASS_PUSH, BYPASS_PULL_REQUEST = 128, 32768
BYPASSES = {
    BYPASS_PUSH: "Bypass policies when pushing",
    BYPASS_PULL_REQUEST: "Bypass policies when completing pull requests",
}
PERMISSIONS = {
    READ: "Read",
    CONTRIBUTE: "Contribute",
    FORCE_PUSH: "Force push",
    CREATE_BRANCH: "Create branch",
    CREATE_TAG: "Create tag",
    PULL_REQUESTS: "Contribute to pull requests",
}
PRESENT, ABSENT, DIFFERENT, ADDED = "present", "absent", "different", "added"
HELD = "held"
GROUP, MEMBERSHIP = "Group", "Member of Contributors"
CONTRIBUTORS = "Contributors"
TAGGING_KEPT_FROM = ("Contributors", "Build Administrators", "Project Administrators")
SERVER_OWN = ("Project Collection Administrators", "Project Collection Service Accounts")
GROUP_KIND = "Microsoft.TeamFoundation.Identity"
ON_PROJECT = "set it to Not set on All Repositories, where the project's level gives it"
ON_REPOSITORY = "set it to Not set on the repository, which gives it"


@dataclass(frozen=True)
class Wanted:
    """A group the settings file names, with the line that names it."""

    name: str
    line: str


@dataclass(frozen=True)
class Group:
    """A group of the project: its id, descriptor, name, and the descriptors of its groups."""

    id: str
    descriptor: str
    name: str
    member_of: tuple[str, ...] = ()


@dataclass(frozen=True)
class Groups:
    """The project's group scope, the security identifier its groups start with, and its groups."""

    scope: str
    sid: str
    found: tuple[Group, ...]

    def named(self, name: str) -> Group | None:
        """Return the project's group of that name, ignoring capitals, or None."""
        return next((g for g in self.found if g.name.casefold() == name.casefold()), None)


@dataclass(frozen=True)
class Need:
    """A holder and the permissions on each repository the team needs it to have, or to lack."""

    holder: str
    descriptor: str | None
    bits: int
    missing: str = "the kit gives it once the group is made"


@dataclass(frozen=True)
class Entry:
    """A holder's permissions on a repository: allowed, denied, and in effect."""

    allow: int
    deny: int
    effective: int


@dataclass(frozen=True)
class Repository:
    """A repository, its token, its holders' entries and names, and what it allows itself."""

    name: str
    token: str
    entries: dict[str, Entry]
    names: dict[str, str]
    own: dict[str, int] = field(default_factory=dict)

    def where(self, descriptor: str, bit: int) -> str:
        """Return where to take the right away: the repository where it allows it, else above."""
        return ON_REPOSITORY if self.own.get(descriptor, 0) & bit else ON_PROJECT


@dataclass(frozen=True)
class Row:
    """A group or permission item, its result, what differs, and what a write needs to add it."""

    subject: str
    holder: str
    item: str
    result: str
    detail: str = ""
    addable: bool = False
    token: str = ""
    descriptor: str = ""
    bit: int = 0


def short(name: str) -> str:
    """Return a group's name without the project's name in brackets before it."""
    return name.rsplit("\\", 1)[-1].strip()


def wanted_groups(found: settings_module.Settings) -> list[Wanted]:
    """Return the groups the settings lines name, each once, under the first line naming it."""
    named = [
        Wanted(found.approver_group, "work_tracking.approver_group"),
        Wanted(found.team_lead_group, "code.team_lead_group"),
        Wanted(found.project_lead_group, "code.project_lead_group"),
        *(
            Wanted(r.group, "policies.required_reviewers")
            for r in (found.policies.required_reviewers if found.policies else [])
        ),
        *(Wanted(g, "code.tag_groups") for g in found.tag_groups),
    ]
    wanted: list[Wanted] = []
    for one in named:
        name = short(one.name)
        if name and name.casefold() not in (w.name.casefold() for w in wanted):
            wanted.append(Wanted(name, one.line))
    return wanted


def compare_groups(wanted: list[Wanted], groups: Groups) -> list[Row]:
    """Compare each group with the project's.

    Outcomes: a group the project has reads present, and one it lacks absent and made; its
    membership of Contributors reads present where the group is in Contributors, and absent and
    added otherwise, or not added where the project has no Contributors group.
    """
    contributors = groups.named(CONTRIBUTORS)
    rows = []
    for one in wanted:
        found = groups.named(one.name)
        if found:
            rows.append(Row(one.name, "", GROUP, PRESENT))
        else:
            rows.append(Row(one.name, "", GROUP, ABSENT, "the kit makes it", True))
        if contributors is None:
            rows.append(Row(one.name, "", MEMBERSHIP, ABSENT, "the project has no Contributors"))
        elif found and contributors.descriptor in found.member_of:
            rows.append(Row(one.name, "", MEMBERSHIP, PRESENT))
        else:
            rows.append(Row(one.name, "", MEMBERSHIP, ABSENT, "", True))
    return rows


class Writer(Protocol):
    """The server writes the groups and permissions take."""

    def make_group(self, scope: str, descriptor: str, name: str, description: str) -> str: ...

    def add_member(self, group: str, member: str) -> None: ...

    def grant(self, token: str, descriptor: str, bits: int) -> None: ...


def _number() -> int:
    return secrets.randbits(32)


def apply_groups(
    rows: list[Row],
    wanted: list[Wanted],
    groups: Groups,
    writer: Writer,
    number: Callable[[], int] = _number,
) -> list[Row]:
    """Make each absent group, then add each absent membership of Contributors.

    Outcomes: a group is made in the project's scope, its descriptor the project's security
    identifier then `-1-` and four random numbers, the form the server gives a group it makes;
    each membership is added once; the rows written are returned.
    """
    lines = {w.name.casefold(): w.line for w in wanted}
    made: dict[str, Group] = {}
    done = []
    for row in (r for r in rows if r.item == GROUP and r.result == ABSENT and r.addable):
        parts = "-".join(str(number()) for _ in range(4))
        descriptor = f"{GROUP_KIND};{groups.sid}-1-{parts}"
        line = lines[row.subject.casefold()]
        description = f"The group the settings file's {line} line names"
        made_id = writer.make_group(groups.scope, descriptor, row.subject, description)
        made[row.subject.casefold()] = Group(made_id, descriptor, row.subject)
        done.append(row)
    contributors = groups.named(CONTRIBUTORS)
    for row in (r for r in rows if r.item == MEMBERSHIP and r.result == ABSENT and r.addable):
        group = made.get(row.subject.casefold()) or groups.named(row.subject)
        if contributors and group:
            writer.add_member(contributors.id, group.id)
            done.append(row)
    return done


def permission_needs(
    found: settings_module.Settings, groups: Groups, build_service: tuple[str, str | None]
) -> tuple[list[Need], list[Need]]:
    """Return the permissions the holders need, then the holders the team keeps tagging from."""
    service, service_descriptor = build_service

    def descriptor(name: str) -> str | None:
        group = groups.named(name)
        return group.descriptor if group else None

    wanted_tags = [short(g) for g in found.tag_groups]
    needs = [Need(g, descriptor(g), READ | CREATE_TAG) for g in wanted_tags]
    needs.append(
        Need(service, service_descriptor, READ | PULL_REQUESTS, f"the server has no user {service}")
    )
    needs.append(
        Need(
            CONTRIBUTORS,
            descriptor(CONTRIBUTORS),
            READ | CONTRIBUTE | CREATE_BRANCH | PULL_REQUESTS,
        )
    )
    kept = [Need(g, descriptor(g), CREATE_TAG) for g in TAGGING_KEPT_FROM if descriptor(g)]
    if service_descriptor:
        kept.append(Need(service, service_descriptor, CREATE_TAG))
    return needs, kept


def _bits(bits: int) -> list[int]:
    return [bit for bit in PERMISSIONS if bits & bit]


def compare_permissions(
    needs: list[Need], kept: list[Need], repositories: list[Repository]
) -> list[Row]:
    """Compare the holders' permissions on each repository with what the team needs.

    Outcomes: a permission in the holder's effective permissions reads present; one the entry
    denies reads different and is kept; one missing reads absent and is given, or not given
    where the group is not made yet; tagging held by a holder the team keeps it from, and force
    push held by any holder other than the server's own groups, read different; a right that
    bypasses the branch policies reads held for each holder other than the server's own groups,
    which lists the holder and does not fail the check.
    """
    rows = []
    for repository in repositories:
        for need in needs:
            for bit in _bits(need.bits):
                rows.append(_needed(repository, need, bit))
        for need in kept:
            entry = repository.entries.get(str(need.descriptor))
            if entry and entry.effective & CREATE_TAG:
                detail = repository.where(str(need.descriptor), CREATE_TAG)
                rows.append(
                    Row(repository.name, need.holder, PERMISSIONS[CREATE_TAG], DIFFERENT, detail)
                )
        for descriptor, entry in repository.entries.items():
            name = repository.names.get(descriptor, descriptor)
            if entry.effective & FORCE_PUSH and short(name) not in SERVER_OWN:
                detail = repository.where(descriptor, FORCE_PUSH)
                rows.append(Row(repository.name, name, PERMISSIONS[FORCE_PUSH], DIFFERENT, detail))
        for descriptor, entry in repository.entries.items():
            name = repository.names.get(descriptor, descriptor)
            if short(name) in SERVER_OWN:
                continue
            for bit, right in BYPASSES.items():
                if entry.effective & bit:
                    where = repository.where(descriptor, bit)
                    rows.append(Row(repository.name, name, right, HELD, where))
    return rows


def _needed(repository: Repository, need: Need, bit: int) -> Row:
    name = PERMISSIONS[bit]
    if need.descriptor is None:
        return Row(repository.name, need.holder, name, ABSENT, need.missing)
    entry = repository.entries.get(need.descriptor, Entry(0, 0, 0))
    if entry.effective & bit:
        return Row(repository.name, need.holder, name, PRESENT)
    if entry.deny & bit:
        return Row(repository.name, need.holder, name, DIFFERENT, "denied on the repository")
    return Row(
        repository.name, need.holder, name, ABSENT, "", True, repository.token, need.descriptor, bit
    )


def apply_permissions(rows: list[Row], writer: Writer) -> list[Row]:
    """Give each holder its absent permissions on a repository in one write; return the rows."""
    adding = [r for r in rows if r.result == ABSENT and r.addable]
    grants: dict[tuple[str, str], int] = {}
    for row in adding:
        grants[(row.token, row.descriptor)] = grants.get((row.token, row.descriptor), 0) | row.bit
    for (token, descriptor), bits in grants.items():
        writer.grant(token, descriptor, bits)
    return adding


def mark(rows: list[Row], done: list[Row]) -> list[Row]:
    """Return the rows with each row written read as added."""
    return [replace(r, result=ADDED, detail="", addable=False) if r in done else r for r in rows]


class Reader(Protocol):
    """The server reads the groups and permissions take."""

    def project_scope(self, project: str) -> tuple[str, str]: ...

    def groups(self, scope: str) -> list[tuple[str, str, str, tuple[str, ...]]]: ...

    def identity_descriptor(self, name: str) -> str | None: ...

    def repository(self, project: str, name: str) -> tuple[str, str]: ...

    def acl(
        self, token: str, descriptors: list[str] | None = None
    ) -> dict[str, tuple[int, int, int]]: ...

    def descriptor_names(self, descriptors: list[str]) -> dict[str, str]: ...


def read_groups(reader: Reader, project: str) -> Groups:
    """Read the project's group scope and its groups."""
    scope, sid = reader.project_scope(project)
    return Groups(scope, sid, tuple(Group(*found) for found in reader.groups(scope)))


def build_service(found: settings_module.Settings, reader: Reader) -> tuple[str, str | None]:
    """Return the name of the project's build service user and its descriptor, or None."""
    collection, project = found.require_work_tracking()
    name = f"{project} Build Service ({collection.rstrip('/').rsplit('/', 1)[-1]})"
    return name, reader.identity_descriptor(name)


def read_repositories(
    found: settings_module.Settings, needs: list[Need], reader: Reader
) -> list[Repository]:
    """Read each repository's entries, the repository's over the project's level, with names."""
    _, project = found.require_work_tracking()
    wanted = [n.descriptor for n in needs if n.descriptor]
    repositories = []
    for name, _ in found.repositories():
        repository_id, project_id = reader.repository(project, name)
        token = f"repoV2/{project_id}/{repository_id}"
        own = reader.acl(token)
        entries = {
            **reader.acl(f"repoV2/{project_id}"),
            **own,
            **(reader.acl(token, wanted) if wanted else {}),
        }
        names = reader.descriptor_names(sorted(entries))
        repositories.append(
            Repository(
                name,
                token,
                {d: Entry(*e) for d, e in entries.items()},
                names,
                {d: e[0] for d, e in own.items()},
            )
        )
    return repositories
