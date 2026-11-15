"""Compare the branch policies the server applies with those the settings file states."""

import json
import os
import re
import sqlite3
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Protocol

from cmkit import branching, output, settings_check, table
from cmkit import settings as settings_module
from cmkit.ado import Client, CredentialRefused, ServerError, Unreachable
from cmkit.errors import Failure
from cmkit.pipeline.audit import group_named
from cmkit.record import store
from cmkit.settings import Policies

__all__ = ["Client", "command"]

REVIEWERS = "Minimum number of reviewers"
LINKING = "Work item linking"
BUILD = "Build"
MERGE = "Require a merge strategy"
REQUIRED = "Required reviewers"
PRESENT, ABSENT, DIFFERENT, NOT_STATED = "present", "absent", "different", "not stated"
ADDED = "added"
GATE_STEP, CONTINUES = "Gate step", "continues on error"
NO_BUILD_LINE = "no build line in the repository's table"
RUNS_GATE = re.compile(r"\bcm(?:\.exe)?[\"']?\s+pipeline\s+gate\b")
ITEM = re.compile(r"^(\s*)- ")
EXTENDS_STAGE = re.compile(r"^\s*template:\s*compliance/pipeline\.yml@", re.MULTILINE)
STAGE = "compliance/pipeline.yml"
TEMPLATE = "Required template"
CONTINUE = re.compile(r"^\s*continueOnError:\s*(?:true|True|yes)\s*$")


@dataclass(frozen=True)
class Stated:
    """A policy the settings file states: its type's name, its pipeline or group, its settings."""

    kind: str
    name: str
    settings: dict[str, Any]


@dataclass(frozen=True)
class Branch:
    """A policy on the server that covers a branch, with its pipeline's or groups' names."""

    id: int
    kind: str
    enabled: bool
    blocking: bool
    settings: dict[str, Any]
    names: tuple[str, ...]


@dataclass(frozen=True)
class Result:
    """One row of the check: a repository, a policy, its result, and what differs."""

    repository: str
    policy: str
    result: str
    detail: str


def covers(entry: dict[str, Any], repository_id: str, branch: str) -> bool:
    """Say whether a policy's scope entry covers the repository's branch, as the server applies it.

    Outcomes: covered where the entry names the repository or none, and names the branch exactly,
    a prefix of its ref, or no branch; not covered where it names another repository or branch.
    """
    if entry.get("repositoryId") not in (None, repository_id):
        return False
    ref = entry.get("refName")
    if ref is None:
        return True
    wanted = f"refs/heads/{branch}"
    if entry.get("matchKind") == "Prefix":
        return wanted.startswith(str(ref))
    return bool(ref == wanted)


def _reviewer_settings(policies: Policies, patterns: tuple[str, ...]) -> dict[str, Any]:
    """Return a required reviewer group's paths, and whether the author's vote counts."""
    return {
        "filenamePatterns": list(patterns),
        "creatorVoteCounts": policies.creator_vote_counts,
    }


def stated(policies: Policies, repository: str = "") -> list[Stated]:
    """Return the policies to check: the kit's four always, the team's where a line states them.

    Outcomes: the Build policy names the repository's own pipeline, from builds, else build; no
    Build policy is stated for a repository whose table has no build line.
    """
    found = [
        Stated(
            REVIEWERS,
            "",
            {
                "minimumApproverCount": policies.minimum_approver_count,
                "creatorVoteCounts": policies.creator_vote_counts,
                "resetOnSourcePush": policies.reset_on_source_push,
                "blockLastPusherVote": policies.block_last_pusher_vote,
            },
        ),
        Stated(LINKING, "", {}),
    ]
    if policies.build_of(repository):
        found.append(Stated(BUILD, policies.build_of(repository), {}))
    if policies.merge_strategy:
        found.append(Stated(MERGE, "", dict(policies.merge_strategy)))
    found.extend(
        Stated(REQUIRED, r.group, _reviewer_settings(policies, r.filename_patterns))
        for r in policies.required_reviewers
        if not r.branches
    )
    return found


def protecting(policies: Policies, item: str) -> list[Stated]:
    """Return the policies that make a protected branch take changes by pull request alone.

    Outcomes: the reviewer count and the work item link, as stated for the integration branch,
    then each required reviewer whose branches line names the item.
    """
    found = stated(policies)[:2]
    found.extend(
        Stated(REQUIRED, r.group, _reviewer_settings(policies, r.filename_patterns))
        for r in policies.required_reviewers
        if item in r.branches
    )
    return found


def scope_of(item: str) -> tuple[str, str]:
    """Return the ref and the match kind of the policy scope that covers a branch item.

    Outcomes: an item that ends in a star is a prefix match on the text before the star, so
    a branch made later is covered; another item is an exact match on the branch.
    """
    if item.endswith("*"):
        return f"refs/heads/{item[:-1]}", "Prefix"
    return f"refs/heads/{item}", "Exact"


def protects(entry: dict[str, Any], repository_id: str, item: str) -> bool:
    """Say whether a policy's scope entry covers each branch a branch item names.

    Outcomes: for an item with no star, as the entry covers that branch; for an item that ends
    in a star, covered where the entry is a prefix match on the item's start or on less, or
    names no branch, and not covered by an entry that names one branch exactly.
    """
    if not item.endswith("*"):
        return covers(entry, repository_id, item)
    if entry.get("repositoryId") not in (None, repository_id):
        return False
    ref = entry.get("refName")
    if ref is None:
        return True
    return entry.get("matchKind") == "Prefix" and scope_of(item)[0].startswith(str(ref))


def _candidate(want: Stated, policy: Branch) -> bool:
    if policy.kind != want.kind:
        return False
    if want.kind == BUILD:
        return any(n.casefold() == want.name.casefold() for n in policy.names)
    if want.kind == REQUIRED:
        return any(group_named(n, want.name) for n in policy.names)
    return True


def _server_value(policy: Branch, key: str, wanted: Any) -> Any:
    value = policy.settings.get(key)
    if isinstance(wanted, bool):
        return bool(value)
    if isinstance(wanted, list):
        return sorted(value or [])
    return value


def _shown(value: Any) -> str:
    return "none" if value is None else json.dumps(value)


def _differences(want: Stated, policy: Branch) -> list[str]:
    found = [
        f"{flag} false"
        for flag, on in (("isEnabled", policy.enabled), ("isBlocking", policy.blocking))
        if not on
    ]
    for key, wanted in want.settings.items():
        expected = sorted(wanted) if isinstance(wanted, list) else wanted
        server = _server_value(policy, key, wanted)
        if server != expected:
            found.append(
                f"{key} {_shown(server)} on the server, {_shown(expected)} in the settings file"
            )
    return found


def _label(want: Stated) -> str:
    return f"{want.kind} {want.name}" if want.name else want.kind


def compare(repository: str, wanted: list[Stated], branch: list[Branch]) -> list[Result]:
    """Compare the stated policies with the policies on one repository's branch.

    Outcomes: a stated policy with no candidate is absent; one whose candidate is on, blocking,
    and equal in each stated setting is present; otherwise different, naming the first
    candidate's differences; each policy that is no stated policy's candidate is not stated.
    """
    rows: list[Result] = []
    used: set[int] = set()
    for want in wanted:
        policy = _label(want)
        candidates = [p for p in branch if _candidate(want, p)]
        used.update(p.id for p in candidates)
        if not candidates:
            rows.append(Result(repository, policy, ABSENT, ""))
        elif any(not _differences(want, p) for p in candidates):
            rows.append(Result(repository, policy, PRESENT, ""))
        else:
            detail = "; ".join(_differences(want, candidates[0]))
            rows.append(Result(repository, policy, DIFFERENT, detail))
    rows.extend(
        Result(
            repository, " ".join([p.kind, ", ".join(p.names)]).strip(), NOT_STATED, f"policy {p.id}"
        )
        for p in branch
        if p.id not in used
    )
    return rows


def _step(lines: list[str], at: int) -> list[str]:
    """Return the lines of the step a line is in: from its list item to the next at its depth."""
    start = next((i for i in range(at, -1, -1) if ITEM.match(lines[i])), 0)
    found = ITEM.match(lines[start])
    depth = len(found.group(1)) if found else 0
    end = next(
        (
            i
            for i in range(start + 1, len(lines))
            if lines[i].strip() and len(lines[i]) - len(lines[i].lstrip()) <= depth
        ),
        len(lines),
    )
    return lines[start:end]


def gate_step(text: str) -> tuple[str, str]:
    """Read a pipeline file for the step that runs the gate.

    Outcomes: present, where the file extends the compliance stage or a step runs cm pipeline
    gate; continues on error, where that step has continueOnError: true; absent, where no
    step runs it, a comment aside.
    """
    if EXTENDS_STAGE.search(text):
        return PRESENT, "the compliance stage runs it"
    lines = text.splitlines()
    found = [i for i, line in enumerate(lines) if RUNS_GATE.search(line.split("#", 1)[0])]
    if not found:
        return ABSENT, "no step runs cm pipeline gate"
    if any(CONTINUE.match(line) for i in found for line in _step(lines, i)):
        return CONTINUES, "the step that runs cm pipeline gate has continueOnError: true"
    return PRESENT, ""


def exit_code(rows: list[Result]) -> int:
    """Return 1 where a stated policy is absent or different, and 0 otherwise."""
    return 1 if any(r.result in (ABSENT, DIFFERENT, CONTINUES) for r in rows) else 0


def body(
    want: Stated, type_id: str, repository_id: str, branch: str, reference: str | int | None
) -> dict[str, Any]:
    """Return the policy configuration to add: on, blocking, scoped to the branch item.

    Outcomes: scoped to the branch exactly, or by a prefix match for an item that ends in a
    star.
    """
    ref, match = scope_of(branch)
    scope = [{"repositoryId": repository_id, "refName": ref, "matchKind": match}]
    settings: dict[str, Any] = dict(want.settings)
    if want.kind == BUILD:
        settings = {
            "buildDefinitionId": reference,
            "queueOnSourceUpdateOnly": True,
            "manualQueueOnly": False,
            "displayName": None,
            "validDuration": 0,
        }
    elif want.kind == REQUIRED:
        settings = {"requiredReviewerIds": [reference], **settings}
    return {
        "isEnabled": True,
        "isBlocking": True,
        "type": {"id": type_id},
        "settings": {**settings, "scope": scope},
    }


class Writer(Protocol):
    """The server calls the write step makes."""

    def policy_types(self, project: str) -> list[dict[str, Any]]: ...

    def build_definition_id(self, project: str, name: str) -> int | None: ...

    def group_id(self, project: str, group: str) -> str | None: ...

    def create_policy(self, project: str, body: dict[str, Any]) -> None: ...

    def add_check(self, project: str, body: dict[str, Any]) -> None: ...

    def update_check(self, project: str, body: dict[str, Any]) -> None: ...


def _reference(project: str, want: Stated, writer: Writer) -> tuple[str | int | None, str]:
    if want.kind == BUILD:
        found = writer.build_definition_id(project, want.name)
        return found, "" if found is not None else f"make the pipeline {want.name} first"
    if want.kind == REQUIRED:
        group = writer.group_id(project, want.name)
        return group, "" if group else f"make the group [{project}]\\{want.name} first"
    return None, ""


def add(
    project: str,
    wanted: list[Stated],
    rows: list[Result],
    repository_id: str,
    branch: str,
    writer: Writer,
) -> list[Result]:
    """Add each stated policy that reads absent, and return the rows with what was done.

    Outcomes: an absent policy is added and reads added; one whose pipeline or group the server
    lacks stays absent, naming what to make first; a present, different, or not stated policy is
    left as it is.
    """
    by_label = {_label(w): w for w in wanted}
    types: dict[str, str] | None = None
    done: list[Result] = []
    for row in rows:
        want = by_label.get(row.policy)
        if row.result != ABSENT or want is None:
            done.append(row)
            continue
        reference, missing = _reference(project, want, writer)
        if missing:
            done.append(Result(row.repository, row.policy, ABSENT, missing))
            continue
        if types is None:
            types = {str(t["displayName"]): str(t["id"]) for t in writer.policy_types(project)}
        writer.create_policy(
            project, body(want, types[want.kind], repository_id, branch, reference)
        )
        done.append(Result(row.repository, row.policy, ADDED, ""))
    return done


class Reader(Protocol):
    """The server reads the check makes."""

    def repository(self, project: str, name: str) -> tuple[str, str]: ...

    def ref(self, project: str, repository_id: str, branch: str) -> str | None: ...

    def policy_configurations(self, project: str) -> list[dict[str, Any]]: ...

    def identity_names(self, ids: list[str]) -> dict[str, str]: ...

    def checks(self, project: str, kind: str, resource: str) -> list[dict[str, Any]]: ...

    def build_definition_name(self, project: str, definition_id: int) -> str: ...

    def build_definition(self, project: str, name: str) -> dict[str, Any] | None: ...

    def file_text(self, project: str, repository_id: str, path: str, branch: str) -> str | None: ...

    def branch_names(self, project: str, repository_id: str) -> list[str]: ...


class NoBranch(Exception):
    """The repository has no branch of the integration branch's name."""


@dataclass(frozen=True)
class Report:
    """The rows of one check, with the time the server was read."""

    as_of: str
    rows: list[Result]

    def exit(self) -> int:
        """Return the check's exit code."""
        return exit_code(self.rows)


CM_GROUP = "Configuration Management"


def settings_reviewer(policies: Policies) -> Stated:
    """Return the required reviewer the settings repository's branch needs: the CM group."""
    return Stated(REQUIRED, CM_GROUP, _reviewer_settings(policies, ()))


def reads_settings_repository(settings: settings_module.Settings, project: str) -> bool:
    """Return whether a check in the project reads the settings repository: joined, and its own."""
    return settings.layout == "joined" and settings.settings_project == project


def settings_repository_rows(
    repository: str,
    repository_id: str,
    branch: str,
    configurations: list[dict[str, Any]],
    groups: dict[str, str],
    policies: Policies,
) -> list[Result]:
    """Return the row that says whether the CM group must approve the settings repository.

    Outcomes: present where a required reviewer policy on the branch names the group with the
    stated settings; different where its settings differ; else absent.
    """
    found = [
        Branch(
            int(p.get("id", 0)),
            str(p.get("type", {}).get("displayName", "")),
            bool(p.get("isEnabled")),
            bool(p.get("isBlocking")),
            {k: v for k, v in p.get("settings", {}).items() if k != "scope"},
            tuple(
                groups.get(str(i), "") for i in p.get("settings", {}).get("requiredReviewerIds", [])
            ),
        )
        for p in configurations
        if any(covers(e, repository_id, branch) for e in p.get("settings", {}).get("scope", []))
    ]
    wanted = [settings_reviewer(policies)]
    return [row for row in compare(repository, wanted, found) if row.result != NOT_STATED]


def _stage_refs(check: dict[str, Any], project: str, repository: str) -> list[str]:
    """Return the refs at which a required template check lets a pipeline extend the stage."""
    if check.get("type", {}).get("name") != "ExtendsCheck":
        return []
    return [
        str(item.get("repositoryRef"))
        for item in check.get("settings", {}).get("extendsChecks", [])
        if str(item.get("repositoryName", "")).casefold() == f"{project}/{repository}".casefold()
        and item.get("templatePath") == STAGE
    ]


def template_row(
    repository: str, project: str, checks: list[dict[str, Any]], newest: str | None
) -> Result:
    """Return the row that says whether pipelines that read the settings must extend the stage.

    Outcomes: present, naming the newest tag, where a required template check names the stage
    at it; different, where the check names the stage at other tags alone; else absent.
    """
    for check in checks:
        refs = _stage_refs(check, project, repository)
        if not refs:
            continue
        if newest is None or f"refs/tags/{newest}" in refs:
            return Result(
                repository,
                TEMPLATE,
                PRESENT,
                f"{STAGE} at {refs[-1] if newest is None else 'refs/tags/' + newest}",
            )
        return Result(
            repository,
            TEMPLATE,
            DIFFERENT,
            f"{STAGE} at {', '.join(refs)}, not at refs/tags/{newest}",
        )
    return Result(repository, TEMPLATE, ABSENT, STAGE)


def with_tag(check: dict[str, Any], project: str, repository: str, tag: str) -> dict[str, Any]:
    """Return the check with the stage at the tag added to the refs it lets pipelines extend."""
    entry = template_check(project, repository, "", tag)["settings"]["extendsChecks"][0]
    found = dict(check)
    found["settings"] = {
        **check.get("settings", {}),
        "extendsChecks": [*check.get("settings", {}).get("extendsChecks", []), entry],
    }
    return found


def template_check(project: str, repository: str, resource: str, tag: str) -> dict[str, Any]:
    """Return the body of the required template check on the settings repository, at a tag."""
    return {
        "type": {"id": "4020e66e-b0f3-47e1-bc88-48f3cc59b5f3", "name": "ExtendsCheck"},
        "settings": {
            "extendsChecks": [
                {
                    "repositoryType": "git",
                    "repositoryName": f"{project}/{repository}",
                    "repositoryRef": f"refs/tags/{tag}",
                    "templatePath": STAGE,
                }
            ]
        },
        "resource": {"type": "repository", "id": resource},
        "timeout": 43200,
    }


def _branch(policy: dict[str, Any], names: tuple[str, ...]) -> Branch:
    settings = {k: v for k, v in policy.get("settings", {}).items() if k != "scope"}
    kind = str(policy.get("type", {}).get("displayName", ""))
    enabled, blocking = bool(policy.get("isEnabled")), bool(policy.get("isBlocking"))
    return Branch(int(policy["id"]), kind, enabled, blocking, settings, names)


def check(
    settings: settings_module.Settings, reader: Reader, now: str, writer: Writer | None = None
) -> Report:
    """Read the project's policies once and compare each repository's branch with the statement.

    Outcomes: the rows of each repository in the settings file's order, with each absent policy
    added where a writer is given; a required reviewer whose branches line names a protected
    integration branch is among that branch's rows; a gate step row for each branch of the
    server that a release item or a protected item names; NoBranch where a repository has no
    branch of its integration branch's name.
    """
    stated_policies = settings.require_policies()
    _, project = settings.require_work_tracking()
    settings.require_repository()
    _reviewers_branches(settings, stated_policies)
    configurations = reader.policy_configurations(project)
    reviewers = sorted(
        {
            str(i)
            for c in configurations
            for i in c.get("settings", {}).get("requiredReviewerIds", [])
        }
    )
    groups = reader.identity_names(reviewers)
    builds: dict[int, str] = {}
    rows: list[Result] = []
    pipelines: dict[str, str] = {}
    for repository, branch in settings.repositories():
        repository_id, _ = reader.repository(project, repository)
        if reader.ref(project, repository_id, branch) is None:
            raise NoBranch(
                f"Repository {repository} has no branch {branch}; check its integration_branch line"
            )
        found = []
        for policy in configurations:
            scope = policy.get("settings", {}).get("scope", [])
            if not any(covers(entry, repository_id, branch) for entry in scope):
                continue
            definition = policy.get("settings", {}).get("buildDefinitionId")
            if definition is not None and int(definition) not in builds:
                builds[int(definition)] = reader.build_definition_name(project, int(definition))
            names = (
                (builds[int(definition)],)
                if definition is not None
                else tuple(
                    groups[str(i)]
                    for i in policy.get("settings", {}).get("requiredReviewerIds", [])
                    if str(i) in groups
                )
            )
            found.append(_branch(policy, names))
        wanted = stated(stated_policies, repository)
        if branch in branching.of(settings, repository).protected:
            wanted += protecting(stated_policies, branch)[2:]
        compared = compare(repository, wanted, found)
        if writer is not None:
            compared = add(project, wanted, compared, repository_id, branch, writer)
        rows.extend(compared)
        pipeline = next((w.name for w in wanted if w.kind == BUILD), "")
        if not pipeline:
            rows.append(Result(repository, BUILD, ABSENT, NO_BUILD_LINE))
            rows.append(Result(repository, GATE_STEP, ABSENT, NO_BUILD_LINE))
            continue
        rows.append(_gate_row(reader, project, repository, repository_id, branch, pipeline))
        pipelines[repository] = pipeline
    for repository, branch in settings.repositories():
        repository_id, _ = reader.repository(project, repository)
        scheme = branching.of(settings, repository)
        for item in scheme.protected:
            if item == branch:
                continue
            found = [
                _branch(policy, _names(policy, groups, builds, reader, project))
                for policy in configurations
                if any(
                    protects(entry, repository_id, item)
                    for entry in policy.get("settings", {}).get("scope", [])
                )
            ]
            wanted = protecting(stated_policies, item)
            compared = [
                row for row in compare(repository, wanted, found) if row.result != NOT_STATED
            ]
            if writer is not None:
                compared = add(project, wanted, compared, repository_id, item, writer)
            rows.extend(
                Result(row.repository, f"{row.policy} on {item}", row.result, row.detail)
                for row in compared
            )
        if scheme.protected and repository in pipelines:
            for gated in scheme.gated_branches(reader.branch_names(project, repository_id)):
                read = _gate_row(
                    reader, project, repository, repository_id, gated, pipelines[repository]
                )
                rows.append(Result(repository, f"{GATE_STEP} on {gated}", read.result, read.detail))
    if reads_settings_repository(settings, project):
        settings_id, project_id = reader.repository(project, settings.settings_repository)
        compared = settings_repository_rows(
            settings.settings_repository,
            settings_id,
            settings.settings_branch,
            configurations,
            groups,
            stated_policies,
        )
        if writer is not None:
            compared = add(
                project,
                [settings_reviewer(stated_policies)],
                compared,
                settings_id,
                settings.settings_branch,
                writer,
            )
        rows.extend(compared)
        resource = f"{project_id}.{settings_id}"
        tag = settings_check.newest_tag(settings.folder)
        checks = reader.checks(project, "repository", resource)
        row = template_row(settings.settings_repository, project, checks, tag)
        if writer is not None and tag is not None and row.result in (ABSENT, DIFFERENT):
            name = settings.settings_repository
            existing = next((c for c in checks if _stage_refs(c, project, name)), None)
            if existing is None:
                writer.add_check(project, template_check(project, name, resource, tag))
            else:
                writer.update_check(project, with_tag(existing, project, name, tag))
            row = Result(row.repository, TEMPLATE, ADDED, f"{STAGE} at refs/tags/{tag}")
        rows.append(row)
    return Report(now, rows)


def _names(
    policy: dict[str, Any],
    groups: dict[str, str],
    builds: dict[int, str],
    reader: Reader,
    project: str,
) -> tuple[str, ...]:
    """Return the pipeline a build policy names, or the groups a reviewer policy names."""
    definition = policy.get("settings", {}).get("buildDefinitionId")
    if definition is None:
        return tuple(
            groups[str(i)]
            for i in policy.get("settings", {}).get("requiredReviewerIds", [])
            if str(i) in groups
        )
    if int(definition) not in builds:
        builds[int(definition)] = reader.build_definition_name(project, int(definition))
    return (builds[int(definition)],)


def _reviewers_branches(settings: settings_module.Settings, policies: Policies) -> None:
    """Raise Failure naming a required reviewer's branch that no repository protects."""
    protected = {
        item
        for repository, _ in settings.repositories()
        for item in branching.of(settings, repository).protected
    }
    for reviewer in policies.required_reviewers:
        for item in reviewer.branches:
            if item not in protected:
                raise Failure(
                    f"Settings file policies.required_reviewers names the branch {item} for"
                    f" {reviewer.group}, which no repository's branching scheme protects"
                )


def _gate_row(
    reader: Reader, project: str, repository: str, repository_id: str, branch: str, name: str
) -> Result:
    """Read the gate step of the pipeline the repository's Build policy names, on its branch."""
    definition = reader.build_definition(project, name)
    path = str((definition or {}).get("process", {}).get("yamlFilename", ""))
    text = reader.file_text(project, repository_id, path, branch) if path else None
    if text is None:
        missing = f"no pipeline {name}" if definition is None else f"no {path} on {branch}"
        return Result(repository, GATE_STEP, ABSENT, missing)
    reading, detail = gate_step(text)
    return Result(repository, GATE_STEP, reading, detail or f"{name}, {path}")


def gate_reading(db: Any, repository: str) -> tuple[str, str, str] | None:
    """Return the repository's newest gate step reading, its detail, and when, or None."""
    try:
        found = db.execute(
            "SELECT reading, detail, read_at FROM gate_step WHERE repository = ? COLLATE NOCASE",
            (repository,),
        ).fetchone()
    except sqlite3.OperationalError:
        return None
    return (str(found[0]), str(found[1] or ""), str(found[2])) if found else None


def keep_readings(folder: Path, report: Report) -> None:
    """Keep each repository's gate step reading in the store, in place of the one before."""
    store.create(folder)
    with store.connect(folder) as db:
        db.executemany(
            "INSERT OR REPLACE INTO gate_step (repository, reading, detail, read_at)"
            " VALUES (?,?,?,?)",
            [
                (r.repository, r.result, r.detail, report.as_of)
                for r in report.rows
                if r.policy == GATE_STEP
            ],
        )


COLUMNS = {"repository": "Repository", "policy": "Policy", "result": "Result", "detail": "Detail"}


def _rows(report: Report) -> list[dict[str, str]]:
    return [{COLUMNS[k]: v for k, v in asdict(r).items()} for r in report.rows]


def _now() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def command(
    settings: settings_module.Settings, as_json: bool, write: bool = False
) -> tuple[int, str]:
    """Run the check from the command, adding the absent policies with write; exit 0, 1, or 2."""
    try:
        settings.require_policies()
        collection, _ = settings.require_work_tracking()
        settings.require_repository()
    except settings_module.SettingMissing as error:
        raise Failure(str(error)) from error
    token = os.environ.get(settings.token_variable)
    if not token:
        raise Failure(f"Environment variable {settings.token_variable} is not set")
    try:
        client = Client(collection, token)
        report = check(settings, client, _now(), client if write else None)
    except (CredentialRefused, Unreachable, ServerError, NoBranch) as error:
        raise Failure(str(error)) from error
    rows = _rows(report)
    keep_readings(settings.folder, report)
    evidence = output.evidence_path(settings.output_folder, "policies", report.as_of)
    kept = {
        "workspace": settings.name,
        "network": settings.network,
        "project": settings.project,
        "as_of": report.as_of,
    }
    evidence.write_text(json.dumps({**kept, "rows": rows, "exit": report.exit()}, indent=2))
    if as_json:
        body = {
            "as_of": report.as_of,
            "rows": rows,
            "evidence": str(evidence),
            "exit": report.exit(),
        }
        return report.exit(), json.dumps(body, indent=2)
    lines = [f"As of {report.as_of} (server read)", table.render(rows), f"Evidence: {evidence}"]
    return report.exit(), "\n".join(lines)
