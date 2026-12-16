"""Make the pull request pipeline on its file and grant it the file's agent pool."""

import json
from dataclasses import asdict, dataclass
from typing import Any

from cmkit import settings as settings_module
from cmkit import signin, table
from cmkit.ado import FILE_TRIGGER, Client, CredentialRefused, ServerError, Unreachable
from cmkit.errors import Failure

__all__ = ["Client", "command"]

FILE = "/cm-pipeline.yml"
PRESENT, ABSENT, DIFFERENT, ADDED = "present", "absent", "different", "added"


@dataclass(frozen=True)
class Result:
    """One part of the setup: the pipeline or its pool's grant, its result, and what differs."""

    part: str
    result: str
    detail: str


def _block(lines: list[str], key: str) -> tuple[str, list[str]]:
    """Return a top-level key's value on its line and the indented lines below it."""
    for number, line in enumerate(lines):
        if line.startswith(f"{key}:"):
            below = []
            for following in lines[number + 1 :]:
                if following.strip() and not following.startswith((" ", "#")):
                    break
                below.append(following.strip())
            return line[len(key) + 1 :].strip(), below
    return "", []


def _value(lines: list[str], key: str) -> str:
    return next((n[len(key) + 1 :].strip() for n in lines if n.startswith(f"{key}:")), "")


def pool_of(text: str) -> str | None:
    """Return the agent pool the pipeline file names, or None where it names none.

    Outcomes: the value on the pool line or on its name line; the value of the variable
    `$(<variable>)` names; none for no pool, a placeholder, or a variable the file lacks.
    """
    lines = text.splitlines()
    value, below = _block(lines, "pool")
    value = (value or _value(below, "name")).strip("'\"")
    if value.startswith("$(") and value.endswith(")"):
        value = _value(_block(lines, "variables")[1], value[2:-1]).strip("'\"")
    return value if value and not value.startswith("<") else None


def pipeline_row(
    name: str, repository_id: str, definition: dict[str, Any] | None, file: str = FILE
) -> Result:
    """Compare the pipeline of the name with one on the file in the repository.

    Outcomes: none is absent; one on the file in the repository is present; one on another
    file or another repository is different.
    """
    file = "/" + file.lstrip("/")
    part = f"Pipeline {name}"
    if definition is None:
        return Result(part, ABSENT, "")
    if definition.get("repository", {}).get("id") != repository_id:
        return Result(part, DIFFERENT, "runs from another repository")
    path = str(definition.get("process", {}).get("yamlFilename", ""))
    if "/" + path.lstrip("/") != file:
        return Result(part, DIFFERENT, f"runs /{path.lstrip('/')}; the kit's pipeline runs {file}")
    return Result(part, PRESENT, "")


def _from_file(trigger: dict[str, Any]) -> bool:
    return bool(trigger.get("settingsSourceType") == FILE_TRIGGER["settingsSourceType"])


def trigger_row(definition: dict[str, Any] | None) -> Result:
    """Say whether the pipeline starts a build from the branches its file's trigger names.

    Outcomes: no pipeline, or one with no build trigger, is absent; a build trigger read from the
    file is present; a build trigger of the pipeline's own branches is different, since it
    overrides the file's.
    """
    part = "Trigger from the file"
    found = [
        t
        for t in (definition or {}).get("triggers") or []
        if t.get("triggerType") == FILE_TRIGGER["triggerType"]
    ]
    if not found:
        return Result(part, ABSENT, "")
    if any(_from_file(t) for t in found):
        return Result(part, PRESENT, "")
    return Result(part, DIFFERENT, "the pipeline's own branch trigger overrides the file's")


def with_file_trigger(definition: dict[str, Any]) -> dict[str, Any]:
    """Return the pipeline with the trigger that reads the file added beside its others."""
    others = [
        t
        for t in definition.get("triggers") or []
        if t.get("triggerType") != FILE_TRIGGER["triggerType"]
    ]
    return {**definition, "triggers": [*others, FILE_TRIGGER]}


def grant_row(
    pool: str | None, queue: int | None, pipeline: int | None, grant: dict[str, Any] | None
) -> Result:
    """Say whether the file's agent pool is granted to the pipeline.

    Outcomes: no pool in the file is different; a pool the project lacks is absent, naming it;
    a grant to the pipeline or to every pipeline is present; otherwise absent.
    """
    if pool is None:
        return Result(
            "Agent pool", DIFFERENT, "the file names no agent pool; replace <agent-pool> in it"
        )
    part = f"Agent pool {pool}"
    if queue is None:
        detail = f"the project has no agent pool {pool}; add the pool to the project first"
        return Result(part, ABSENT, detail)
    if grant and grant.get("allPipelines", {}).get("authorized"):
        return Result(part, PRESENT, "")
    granted = {int(p["id"]) for p in (grant or {}).get("pipelines", []) if p.get("authorized")}
    return Result(part, PRESENT if pipeline in granted else ABSENT, "")


def exit_code(rows: list[Result]) -> int:
    """Return 1 where a part is absent or different, and 0 otherwise."""
    return 1 if any(r.result in (ABSENT, DIFFERENT) for r in rows) else 0


def _setup(
    found: settings_module.Settings,
    client: Client,
    branch: str,
    write: bool,
    file: str,
    named: str | None = None,
) -> list[Result]:
    _, project = found.require_work_tracking()
    repository = found.require_repository()
    name = named or found.require_policies().build_of(repository)
    if not name:
        raise Failure(
            f"Settings file names no code.repositories.{repository}.build; name the pipeline"
            " that validates the repository's pull requests, or give it on the build line of"
            f" {repository}'s cm-repository.toml in the split layout"
        )
    repository_id, _ = client.repository(project, repository)
    text = client.file_text(project, repository_id, file, branch)
    if text is None:
        raise Failure(f"Branch {branch} of repository {repository} has no {file.lstrip('/')}")
    pool = pool_of(text)
    queue = client.queue_id(project, pool) if pool else None
    definition = client.build_definition(project, name)
    pipeline = pipeline_row(name, repository_id, definition, file)
    trigger = trigger_row(definition)
    if write and pipeline.result == ABSENT and queue is not None:
        made = client.create_definition(project, name, repository_id, branch, queue, file)
        definition = {"id": made}
        pipeline = Result(pipeline.part, ADDED, "")
        trigger = Result(trigger.part, ADDED, "")
    elif write and pipeline.result == PRESENT and trigger.result == ABSENT and definition:
        client.update_definition(project, with_file_trigger(definition))
        trigger = Result(trigger.part, ADDED, "")
    identity = int(definition["id"]) if definition else None
    grant = client.pool_grant(project, queue) if queue is not None and identity else None
    granted = grant_row(pool, queue, identity, grant)
    if write and granted.result == ABSENT and queue is not None and identity is not None:
        client.grant_pool(project, queue, identity)
        granted = Result(granted.part, ADDED, "")
    return [pipeline, trigger, granted]


def command(
    found: settings_module.Settings,
    branch: str,
    write: bool,
    as_json: bool,
    file: str = FILE,
    repository: str | None = None,
    name: str | None = None,
) -> tuple[int, str]:
    """Run the setup of a repository's pipeline from the command; exit 0, 1, or 2.

    Outcomes: the repository given, else the code section's, under the name given, else its
    pull request pipeline's name.
    """
    try:
        found = found.as_code(repository)
        collection, _ = found.require_work_tracking()
        found.require_policies()
        found.require_repository()
    except settings_module.SettingMissing as error:
        raise Failure(str(error)) from error
    token = signin.token(found.auth, found.token_variable)
    if not token:
        raise Failure(signin.missing(found.auth, found.token_variable))
    try:
        rows = _setup(
            found,
            Client(collection, token, bearer=signin.bearer(found.auth)),
            branch,
            write,
            "/" + file.lstrip("/"),
            name,
        )
    except (CredentialRefused, Unreachable, ServerError) as error:
        raise Failure(str(error)) from error
    shown = [{"Part": r.part, "Result": r.result, "Detail": r.detail} for r in rows]
    code = exit_code(rows)
    if as_json:
        return code, json.dumps({"rows": [asdict(r) for r in rows], "exit": code}, indent=2)
    return code, table.render(shown)
