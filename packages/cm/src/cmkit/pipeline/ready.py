"""cm pipeline ready: whether a repository's integration branch is ready for new work."""

import json
import re
from dataclasses import asdict, dataclass, field
from typing import Any

from cmkit import settings as settings_module
from cmkit import signin
from cmkit.ado import Client, CredentialRefused, ServerError, Unreachable
from cmkit.errors import Failure

GATE_STEP = "Stop the build when the change is not approved"
FLAGGED_HEADING = "Flagged commits beneath it:"
STAMP = re.compile(r"^\d{4}-\d{2}-\d{2}T\S+Z ")
COMMIT_ROW = re.compile(r"^[0-9a-f]{7,40}\s")


@dataclass(frozen=True)
class Readiness:
    """A repository's integration branch, its last build, and the Feature, where one is named."""

    repository: str
    branch: str
    build: dict[str, str] | None
    failed_step: str | None
    flagged: list[dict[str, str]] = field(default_factory=list)
    feature: dict[str, Any] | None = None
    approved_state: str = ""

    def ready(self) -> bool:
        """Return whether the last build passed and the Feature, where named, is approved."""
        if self.build is None or self.build["result"] != "succeeded":
            return False
        return self.feature is None or self.feature["state"] == self.approved_state


def failed_step(records: list[dict[str, Any]]) -> str | None:
    """Return the name of the first step of the timeline whose result is failed, or None.

    Outcomes: the failed task with the lowest order; None where no task failed.
    """
    tasks = [r for r in records if r.get("type") == "Task" and r.get("result") == "failed"]
    tasks.sort(key=lambda r: int(r.get("order") or 0))
    return str(tasks[0]["name"]) if tasks else None


def flagged_commits(log: str) -> list[dict[str, str]]:
    """Return each commit the gate step's log lists beneath the built commit, with its status.

    Outcomes: one entry for each row under the line Flagged commits beneath it, its first column
    the commit and its last the status; none where the log has no such line.
    """
    lines = [STAMP.sub("", line.rstrip()) for line in log.splitlines()]
    if FLAGGED_HEADING not in lines:
        return []
    found = []
    for line in lines[lines.index(FLAGGED_HEADING) + 2 :]:
        if not COMMIT_ROW.match(line):
            break
        words = line.split()
        found.append({"commit": words[0], "status": words[-1]})
    return found


def readiness(
    repository: str,
    branch: str,
    build: dict[str, Any] | None,
    records: list[dict[str, Any]],
    gate_log: str,
    feature: dict[str, Any] | None,
    approved_state: str,
) -> Readiness:
    """Return the branch's readiness from its last build, the build's timeline, and the gate log.

    Outcomes: no build, not ready; a failed build names its first failed step, and the gate
    step's flagged commits where that step failed; a Feature not in the approved state, not ready.
    """
    if build is None:
        return Readiness(repository, branch, None, None, [], feature, approved_state)
    shown = {
        "number": str(build.get("buildNumber", "")),
        "result": str(build.get("result", "")),
        "finished": str(build.get("finishTime", "")),
    }
    step = failed_step(records) if shown["result"] != "succeeded" else None
    flagged = flagged_commits(gate_log) if step == GATE_STEP else []
    return Readiness(repository, branch, shown, step, flagged, feature, approved_state)


def text(found: Readiness) -> str:
    """Return the readiness as the contract's lines."""
    build = found.build
    rows = [
        ("Repository", found.repository),
        ("Integration branch", found.branch),
        (
            "Last build",
            f"{build['number']}, {build['result']}, {build['finished']}" if build else "none",
        ),
        ("Failed step", found.failed_step or "none"),
        ("Flagged commits", str(len(found.flagged))),
    ]
    lines = [f"{label.ljust(19)}  {value}" for label, value in rows]
    lines += [f"  {f['commit']}  {f['status']}" for f in found.flagged]
    if found.feature:
        lines.append(f"{'Feature'.ljust(19)}  {found.feature['id']}, {found.feature['state']}")
    lines.append(f"{'Ready'.ljust(19)}  {'yes' if found.ready() else 'no'}")
    return "\n".join(lines)


def command(
    settings: settings_module.Settings, repository: str, feature_id: int | None, as_json: bool
) -> tuple[int, str]:
    """Read the branch's last build and the Feature from the server; exit 0, 1, or 2."""
    branch = settings.branch_of(repository)
    if not branch:
        raise Failure(f"Repository {repository} is in no settings file of this workspace")
    try:
        collection, _ = settings.require_work_tracking()
    except settings_module.SettingMissing as error:
        raise Failure(str(error)) from error
    project = settings.project_of(repository) or ""
    token = signin.token(settings.auth, settings.token_variable)
    if not token:
        raise Failure(signin.missing(settings.auth, settings.token_variable))
    try:
        client = Client(collection, token, bearer=signin.bearer(settings.auth))
        repository_id, _ = client.repository(project, repository)
        build = client.last_branch_build(project, repository_id, branch)
        records = client.timeline(project, int(build["id"])) if build else []
        gate_log = ""
        if build and failed_step(records) == GATE_STEP:
            log = next(r for r in records if r.get("name") == GATE_STEP).get("log") or {}
            gate_log = client.build_log(project, int(build["id"]), int(log.get("id", 0)))
        feature = None
        if feature_id is not None:
            item = client.work_items([feature_id], ["System.State"])
            state = str(item[0]["fields"].get("System.State", "")) if item else ""
            feature = {"id": feature_id, "state": state}
    except (CredentialRefused, Unreachable, ServerError) as error:
        raise Failure(str(error)) from error
    found = readiness(
        repository, branch, build, records, gate_log, feature, settings.approved_state
    )
    code = 0 if found.ready() else 1
    if as_json:
        return code, json.dumps({**asdict(found), "ready": found.ready()}, indent=2)
    return code, text(found)
