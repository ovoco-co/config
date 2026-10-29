"""Run the governance commands."""

import json
from collections.abc import Callable
from datetime import UTC, datetime

from cmkit import settings as settings_module
from cmkit import table
from cmkit.change import listing
from cmkit.errors import Failure
from cmkit.governance import approvals, control, findings, settle
from cmkit.record import store
from cmkit.release import audit, history
from cmkit.status import moment

DRY = "Dry run: nothing written"
FAULTS = (
    findings.Refused,
    settle.Refused,
    listing.NoCommits,
    listing.NoWorkItems,
    history.NoTag,
    audit.UnknownRepository,
    moment.NoLoad,
    store.NoStore,
    store.NotAStore,
    store.StoreBusy,
)


def _now() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _guard[Built](settings: settings_module.Settings, build: Callable[[], Built]) -> Built:
    try:
        if (settings.folder / store.STORE_FILE).is_file():
            store.create(settings.folder)
        return build()
    except FAULTS as error:
        raise Failure(str(error)) from error


def assigns(
    settings: settings_module.Settings,
    tag: str,
    since: str | None,
    commit: str,
    owner: str,
    due: str,
    dry_run: bool,
) -> tuple[int, str]:
    """Give a finding an owner and a due date."""
    short = _guard(
        settings,
        lambda: findings.assign(
            settings, settings.folder, tag, since, commit, owner, due, _now(), dry_run
        ),
    )
    line = f"Finding {short} of {tag} assigned to {owner}, due {due}"
    return 0, "\n".join([line, *([DRY] if dry_run else [])])


def accepts(
    settings: settings_module.Settings,
    tag: str,
    since: str | None,
    commit: str,
    by: str | None,
    reason: str | None,
    withdraw: bool,
    dry_run: bool,
) -> tuple[int, str]:
    """Record a person's acceptance of a finding, or withdraw it."""
    folder = settings.folder
    if withdraw:
        short = _guard(
            settings,
            lambda: findings.withdraw(settings, folder, tag, since, commit, _now(), dry_run),
        )
        line = f"Acceptance withdrawn for finding {short} of {tag}"
    elif not by or not reason:
        raise Failure("Give --by and --reason, or --withdraw")
    else:
        short = _guard(
            settings,
            lambda: findings.accept(
                settings, folder, tag, since, commit, by, reason, _now(), dry_run
            ),
        )
        line = f"Finding {short} of {tag} accepted by {by}"
    return 0, "\n".join([line, *([DRY] if dry_run else [])])


def lists(
    settings: settings_module.Settings, tag: str, since: str | None, as_json: bool
) -> tuple[int, str]:
    """List a release's findings; exit 1 when one is open or overdue."""
    report = _guard(settings, lambda: findings.rows(settings, settings.folder, tag, since))
    code = 0 if report.may_ship else 1
    if as_json:
        body = {
            "tag": report.tag,
            "since": report.since,
            "as_of": report.as_of,
            "may_ship": report.may_ship,
            "rows": report.rows,
        }
        return code, json.dumps(body, indent=2)
    still = sum(1 for r in report.rows if r["Disposition"] in findings.STOPPING)
    verdict = (
        "The release may ship"
        if report.may_ship
        else f"The release may not ship: {still} open or overdue"
    )
    lines = [
        f"Release {report.tag} since {report.since or 'the start'}, as of {report.as_of}",
        table.render(report.rows, limits={"Reason": 40}),
        verdict,
    ]
    return code, "\n".join(lines)


def approved(
    settings: settings_module.Settings, kind: str | None, as_json: bool
) -> tuple[int, str]:
    """List the approvals the store has, newest first."""
    rows = _guard(settings, lambda: approvals.rows(settings, settings.folder, kind))
    return 0, table.render(rows, as_json=as_json, limits={"Item": 60})


def controls(
    settings: settings_module.Settings,
    day: str | None,
    by: str | None,
    reason: str | None,
    dry_run: bool,
    as_json: bool,
    commit: str | None = None,
) -> tuple[int, str]:
    """Record the day or the commit the rule governs the integration branch from, or print them."""
    try:
        settings.require_repository()
    except settings_module.SettingMissing as error:
        raise Failure(str(error)) from error
    branch = settings.integration_branch
    if commit is not None:
        if not by or not reason:
            raise Failure("Give --by and --reason with the commit")
        whole = _guard(
            settings,
            lambda: control.record_commit(
                settings, settings.folder, commit, by, reason, _now(), dry_run
            ),
        )
        line = f"{branch} is controlled from commit {whole}, decided by {by}"
        return 0, "\n".join([line, *([DRY] if dry_run else [])])
    if day is None and (by or reason):
        raise Failure("Give the day before --by and --reason")
    if day is None:
        found = _guard(settings, lambda: control.current(settings.folder, branch))
        if as_json:
            return 0, json.dumps(found, indent=2)
        held = _guard(settings, lambda: control.current_commit(settings.folder, branch))
        lines = [table.render([found])] if found is not None else []
        if held is not None:
            lines.append(
                f"{branch} is controlled from commit {held['Commit']},"
                f" decided by {held['Decided by']}: {held['Reason']}"
            )
        return 0, "\n".join(lines or [f"No control change is recorded for {branch}"])
    if not by or not reason:
        raise Failure("Give --by and --reason with the day")
    _guard(
        settings,
        lambda: control.record(settings, settings.folder, day, by, reason, _now(), dry_run),
    )
    line = f"{branch} is controlled from {day}, decided by {by}"
    return 0, "\n".join([line, *([DRY] if dry_run else [])])


def _branch(settings: settings_module.Settings) -> str:
    try:
        settings.require_repository()
    except settings_module.SettingMissing as error:
        raise Failure(str(error)) from error
    return settings.integration_branch


def settles(
    settings: settings_module.Settings,
    commit: str,
    by: str | None,
    reason: str | None,
    withdraw: bool,
    dry_run: bool,
) -> tuple[int, str]:
    """Record a person's acceptance of a commit on the integration branch, or withdraw it."""
    branch = _branch(settings)
    folder = settings.folder
    if withdraw:
        if by or reason:
            raise Failure("--withdraw takes the commit alone")
        whole = _guard(settings, lambda: settle.withdraw(settings, folder, commit, dry_run))
        line = f"The acceptance of commit {whole[:8]} on {branch} is withdrawn"
    else:
        if not by or not reason:
            raise Failure("Give --by and --reason with the commit")
        whole = _guard(
            settings, lambda: settle.record(settings, folder, commit, by, reason, _now(), dry_run)
        )
        line = f"Commit {whole[:8]} on {branch} is accepted by {by}"
    return 0, "\n".join([line, *([DRY] if dry_run else [])])


def settled(settings: settings_module.Settings, as_json: bool) -> tuple[int, str]:
    """List the commits on the integration branch that a person accepted."""
    branch = _branch(settings)
    rows = _guard(settings, lambda: settle.rows(settings, settings.folder))
    if as_json:
        return 0, json.dumps(rows, indent=2)
    if not rows:
        return 0, f"No commit on {branch} is accepted"
    return 0, table.render(rows, limits={"Reason": 48})


def decisions(settings: settings_module.Settings, further: str = "") -> tuple[int, str]:
    """Write the control day and the accepted commits to the file a build reads.

    Outcomes: a further repository's file in a folder of its name, so each has its own.
    """
    _branch(settings)
    path = _guard(settings, lambda: settle.export(settings, settings.folder, _now(), further))
    lines = [
        f"Decisions file: {path}",
        f"A build reads it as {settle.IN_A_BUILD} in its workspace folder",
    ]
    return 0, "\n".join(lines)
