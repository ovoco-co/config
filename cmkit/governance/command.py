"""Run the governance commands."""

import json
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from kitcore import credentials

from cmkit import settings as settings_module
from cmkit import table
from cmkit import workspace as workspace_module
from cmkit.ado import Client, CredentialRefused, ServerError, Unreachable
from cmkit.api import moment
from cmkit.api import now as now
from cmkit.change import listing
from cmkit.errors import Failure
from cmkit.governance import (
    acceptance,
    approvals,
    close,
    confirmation,
    control,
    findings,
    measures,
    policy,
    settle,
)
from cmkit.release import audit, baseline, history
from cmkit.store import store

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


def _guard[Built](settings: settings_module.Settings, build: Callable[[], Built]) -> Built:
    try:
        if workspace_module.store(settings.folder).is_file():
            store.create(settings.folder)
        return build()
    except FAULTS as error:
        raise Failure(str(error)) from error


def confirms(
    settings: settings_module.Settings, tag: str, by: str, reason: str, dry_run: bool
) -> tuple[int, str]:
    """Record the baseline's confirmation; exit 1, recording nothing, while it may not ship."""
    try:
        commit = _guard(
            settings,
            lambda: confirmation.confirm(
                settings, settings.folder, tag, by, reason, now(), dry_run
            ),
        )
    except baseline.Refused as error:
        return 1, str(error)
    line = f"Baseline of {tag} {'to confirm' if dry_run else 'confirmed'}, by {by}, at commit"
    return 0, "\n".join([f"{line} {commit[:8]}", *([DRY] if dry_run else [])])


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
            settings, settings.folder, tag, since, commit, owner, due, now(), dry_run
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
            lambda: findings.withdraw(settings, folder, tag, since, commit, now(), dry_run),
        )
        line = f"Acceptance withdrawn for finding {short} of {tag}"
    elif not by or not reason:
        raise Failure("Give --by and --reason, or --withdraw")
    else:
        short = _guard(
            settings,
            lambda: findings.accept(
                settings, folder, tag, since, commit, by, reason, now(), dry_run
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
    actions = [
        r
        for r in _guard(settings, lambda: acceptance.rows(settings, settings.folder, now()[:10]))
        if r["Action"] != "closed"
        and r["Disposition"] == acceptance.APPROVED
        and not r["Withdrawn by"]
    ]
    if as_json:
        body = {
            "tag": report.tag,
            "since": report.since,
            "as_of": report.as_of,
            "may_ship": report.may_ship,
            "rows": report.rows,
            "actions": actions,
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
    if actions:
        lines += ["Corrective actions open:", table.render(actions)]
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
    tag: str | None = None,
    audit: str = "",
    plan: str = "",
    withdraw: bool = False,
    repository: str | None = None,
) -> tuple[int, str]:
    """Record the day, commit, or audited release the branch is governed from, or print them.

    With withdraw, mark the branch's control commit or control release withdrawn and keep it.
    """
    try:
        settings.require_repository()
    except settings_module.SettingMissing as error:
        raise Failure(str(error)) from error
    branch = settings.integration_branch
    if withdraw:
        if day is not None or commit is not None or tag is not None:
            raise Failure("--withdraw takes no day, commit, or tag")
        if not by or not reason:
            raise Failure("Give --by and --reason with --withdraw: who withdraws it, and why")
        return _withdrawn_control(settings, by, reason, dry_run, repository)
    if tag is not None:
        if not by or not reason:
            raise Failure("Give --by and --reason with the tag")
        marked = _guard(
            settings,
            lambda: control.record_tag(
                settings, settings.folder, tag, by, reason, audit, plan, now(), dry_run
            ),
        )
        line = (
            f"{branch} is controlled from release {tag}, commit {marked[:8]}, decided by {by};"
            " the commits it reaches read before control after the next code load"
        )
        return 0, "\n".join([line, *([DRY] if dry_run else [])])
    if commit is not None:
        if not by or not reason:
            raise Failure("Give --by and --reason with the commit")
        whole = _guard(
            settings,
            lambda: control.record_commit(
                settings, settings.folder, commit, by, reason, now(), dry_run, plan
            ),
        )
        line = f"{branch} is controlled from commit {whole}, decided by {by}"
        return 0, "\n".join([line, *([DRY] if dry_run else [])])
    if day is None and (by or reason):
        raise Failure("Give the day before --by and --reason")
    if day is None:
        found = _guard(
            settings, lambda: policy.lines(settings.folder, listing.line_of(settings), now()[:10])
        )
        if as_json:
            return 0, json.dumps(dict(found), indent=2)
        return 0, "\n".join(
            [f"Policy in effect on {branch}", *(f"{part}: {text}" for part, text in found)]
        )
    if not by or not reason:
        raise Failure("Give --by and --reason with the day")
    _guard(
        settings,
        lambda: control.record(settings, settings.folder, day, by, reason, now(), dry_run, plan),
    )
    line = f"{branch} is controlled from {day}, decided by {by}"
    standing = _guard(
        settings, lambda: control.current_commit(settings.folder, listing.line_of(settings))
    )
    stays = (
        [
            f"{branch} stays controlled from commit {str(standing['Commit'])[:8]}, which"
            " takes the place of a day; the day is recorded and does not change how the branch"
            " reads"
        ]
        if standing
        else []
    )
    return 0, "\n".join([line, *stays, *([DRY] if dry_run else [])])


def _withdrawn_control(
    settings: settings_module.Settings,
    by: str,
    reason: str,
    dry_run: bool,
    repository: str | None,
) -> tuple[int, str]:
    branch = settings.integration_branch
    gone = _guard(
        settings, lambda: control.withdraw(settings, settings.folder, by, reason, now(), dry_run)
    )
    day = _guard(settings, lambda: control.current(settings.folder, listing.line_of(settings)))
    short = str(gone["Commit"])[:8]
    what = (
        f"control release {gone['Tag']}, commit {short},"
        if gone["Kind"] == control.AUDITED
        else f"control commit {short}"
    )
    lines = [
        f"The {what} of {branch} is withdrawn by {by}: {reason}",
        f"{branch} is controlled from {day['Controlled from']} again"
        if day
        else f"{branch} has no control point",
    ]
    after = "Write the decisions file and bring it to the integration branch: " + hint(
        "cm governance decisions", repository
    )
    return 0, "\n".join([*lines, DRY if dry_run else after])


def _branch(settings: settings_module.Settings) -> str:
    try:
        settings.require_repository()
    except settings_module.SettingMissing as error:
        raise Failure(str(error)) from error
    return settings.integration_branch


@dataclass(frozen=True)
class Settle:
    """What `cm governance settle` was given: the commit or acceptance, the run, and the options."""

    named: str | None = None
    start: str | None = None
    through: str | None = None
    by: str | None = None
    reason: str | None = None
    classification: str | None = None
    cause: str | None = None
    action: str | None = None
    owner: str | None = None
    due: str | None = None
    description: str | None = None
    limitations: str | None = None
    closure: str | None = None
    decision: str | None = None
    repository: str | None = None
    report: bool = False
    until: str | None = None
    dry_run: bool = False


DECISIONS = {
    "approve": acceptance.APPROVED,
    "defer": acceptance.DEFERRED,
    "disapprove": acceptance.DISAPPROVED,
    "close": acceptance.CLOSED,
}


def hint(command: str, repository: str | None) -> str:
    """Return a command a message suggests, with the other code repository it was run for."""
    return f"{command} --repository {repository}" if repository else command


def _fields(asked: Settle) -> acceptance.Fields:
    wanted = {
        "--reason": asked.reason,
        "--classification": asked.classification,
        "--cause": asked.cause,
        "--action": asked.action,
        "--owner": asked.owner,
        "--due": asked.due,
    }
    missing = [name for name, value in wanted.items() if not value]
    if missing:
        raise Failure(f"Give {', '.join(missing)} with the commits; each acceptance has them")
    return acceptance.Fields(
        classification=str(asked.classification),
        justification=str(asked.reason),
        cause=str(asked.cause),
        action=str(asked.action),
        owner=str(asked.owner),
        due=str(asked.due),
        description=asked.description or "",
        limitations=asked.limitations or "",
        closure=asked.closure or "When the corrective action is done",
    )


def _run_of(settings: settings_module.Settings, start: str, through: str) -> list[str]:
    try:
        collection, project = settings.require_work_tracking()
        repository = settings.require_repository()
    except settings_module.SettingMissing as error:
        raise Failure(str(error)) from error
    token = credentials.secret(settings.token_variable)
    if not token:
        raise Failure(credentials.missing(settings.token_variable))
    client = Client(collection, token)
    with store.connect(settings.folder) as db:
        named = [
            settle.matching(db, repository, settings.integration_branch, c)
            for c in (start, through)
        ]
    for given, found in zip((start, through), named, strict=True):
        problem = settle.unfound(given, found, settings.integration_branch)
        if problem:
            raise settle.Refused(problem)
    try:
        repository_id, _ = client.repository(project, repository)
        return acceptance.run(client, project, repository_id, named[0][0], named[1][0])
    except (CredentialRefused, Unreachable, ServerError) as error:
        raise Failure(str(error)) from error


def _proposed(settings: settings_module.Settings, asked: Settle) -> tuple[int, str]:
    if not asked.by:
        raise Failure("Give --by, the person who proposes the acceptance")
    fields = _fields(asked)
    if asked.report:
        if asked.named or asked.start or asked.through:
            raise Failure("--report takes no commit")
        if not asked.until:
            raise Failure("Give --until, the last day of the report period, with --report")
        until = asked.until
        proposal = _guard(
            settings,
            lambda: acceptance.propose(
                settings, settings.folder, [], fields, str(asked.by), now(), asked.dry_run, until
            ),
        )
        lines = [
            f"Acceptance {proposal.id} proposed for a report period on"
            f" {settings.integration_branch} until {until}, by {asked.by}",
            *([DRY] if asked.dry_run else [f"Evidence: {proposal.evidence}"]),
            "The chief engineer decides it: "
            + hint(f"cm governance settle {proposal.id} --approve --by <name>", asked.repository),
        ]
        return 0, "\n".join(lines)
    if asked.start or asked.through:
        if not (asked.start and asked.through) or asked.named:
            raise Failure("Give --from and --through together, with no commit")
        commits = _guard(settings, lambda: _run_of(settings, str(asked.start), str(asked.through)))
    else:
        commits = [str(asked.named)]
    proposal = _guard(
        settings,
        lambda: acceptance.propose(
            settings, settings.folder, commits, fields, str(asked.by), now(), asked.dry_run
        ),
    )
    shown = [{k: r[k] for k in ("Commit", "Pull request", "Status", "Date")} for r in proposal.rows]
    lines = [
        f"Acceptance {proposal.id} proposed for {len(shown)} commits on"
        f" {settings.integration_branch} by {asked.by}",
        table.render(shown),
        *([DRY] if asked.dry_run else [f"Evidence: {proposal.evidence}"]),
        "The chief engineer decides it: "
        + hint(f"cm governance settle {proposal.id} --approve --by <name>", asked.repository),
    ]
    return 0, "\n".join(lines)


def settles(settings: settings_module.Settings, asked: Settle) -> tuple[int, str]:
    """Propose an acceptance, record its disposition, set a new due day, or withdraw it."""
    branch = _branch(settings)
    folder = settings.folder
    named = asked.named or ""
    if asked.decision is None:
        if acceptance.is_identifier(named):
            raise Failure(
                f"Give {named} one of --approve, --defer, --disapprove, --close, --reschedule,"
                " or --withdraw"
            )
        return _proposed(settings, asked)
    if not asked.by:
        raise Failure(f"Give --by, the person who decides, with --{asked.decision}")
    by = asked.by
    if asked.decision == "withdraw":
        found = _guard(
            settings,
            lambda: acceptance.withdraw(settings, folder, named, by, now(), asked.dry_run),
        )
        what = found if acceptance.is_identifier(found) else f"the acceptance of commit {found[:8]}"
        line = f"{what[0].upper()}{what[1:]} on {branch} is withdrawn by {by}"
        return 0, "\n".join([line, *([DRY] if asked.dry_run else [])])
    if not acceptance.is_identifier(named):
        raise Failure(f"--{asked.decision} takes an acceptance's identifier, such as A-1")
    if asked.decision == "reschedule":
        if not asked.due:
            raise Failure("Give --due, the new due day, with --reschedule")
        due = asked.due
        _guard(
            settings,
            lambda: acceptance.reschedule(settings, folder, named, due, by, now(), asked.dry_run),
        )
        line = f"The corrective action of {named} on {branch} is due {due}, set by {by}"
        return 0, "\n".join([line, *([DRY] if asked.dry_run else [])])
    disposition = DECISIONS[asked.decision]
    _guard(
        settings,
        lambda: acceptance.decide(
            settings, folder, named, disposition, by, asked.reason or "", now(), asked.dry_run
        ),
    )
    line = f"Acceptance {named} on {branch} is {disposition} by {by}"
    after = (
        [
            "Write the decisions file and bring it to the integration branch: "
            + hint("cm governance decisions", asked.repository)
        ]
        if disposition == acceptance.APPROVED and not asked.dry_run
        else []
    )
    return 0, "\n".join([line, *([DRY] if asked.dry_run else after)])


def each_repository(
    settings: settings_module.Settings,
    read: Callable[[settings_module.Settings], tuple[int, str]],
    as_json: bool,
) -> tuple[int, str]:
    """Run a reading command for each repository, in the settings file's order.

    Outcomes: each repository's result under a line naming it and its branch, or in JSON a list
    with each repository's name, branch, and result; the highest exit code of the runs.
    """
    results = [
        (name, branch, *read(settings.as_code(name))) for name, branch in settings.repositories()
    ]
    code = max(found for _, _, found, _ in results)
    if as_json:
        body = [
            {"repository": name, "branch": branch, "result": json.loads(text)}
            for name, branch, _, text in results
        ]
        return code, json.dumps(body, indent=2)
    return code, "\n\n".join(f"{name} ({branch})\n{text}" for name, branch, _, text in results)


def settled(settings: settings_module.Settings, as_json: bool) -> tuple[int, str]:
    """List the acceptances of the integration branch, then the commits an earlier kit accepted."""
    branch = _branch(settings)
    today = now()[:10]
    found = _guard(settings, lambda: acceptance.rows(settings, settings.folder, today))
    earlier = _guard(settings, lambda: acceptance.earlier(settings, settings.folder))
    if as_json:
        return 0, json.dumps({"acceptances": found, "earlier": earlier}, indent=2)
    if not found and not earlier:
        return 0, f"No acceptance on {branch}"
    lines = [table.render(found)] if found else [f"No acceptance on {branch}"]
    if earlier:
        lines += ["", "Commits cm-kit 0.1.0 accepted on their own:", table.render(earlier)]
    return 0, "\n".join(lines)


def _of_tag(
    settings: settings_module.Settings, tag: str, repository: str | None
) -> tuple[settings_module.Settings, str | None]:
    """Return the settings of the tag's repository, and its name where it is not the default.

    Outcomes: the settings of the repository given, or as they are, for a tag the store lacks;
    Failure where the repository given is not the tag's.
    """
    try:
        with store.connect(settings.folder) as db:
            found = db.execute("SELECT repository FROM tag WHERE name = ?", (tag,)).fetchone()
        own = str(found[0]) if found and found[0] else ""
        if own and repository and own.casefold() != repository.casefold():
            raise Failure(f"Tag {tag} is in {own}, not {repository}")
        named = own or repository
        default = settings.repository or ""
        other = named if named and named.casefold() != default.casefold() else None
        return settings.as_code(named), other
    except settings_module.SettingMissing as error:
        raise Failure(str(error)) from error


def closes(
    settings: settings_module.Settings,
    tag: str,
    by: str | None,
    reason: str | None,
    classification: str,
    withdraw: bool,
    dry_run: bool,
    repository: str | None = None,
) -> tuple[int, str]:
    """Close an audited release, or withdraw its close, on the branch of the tag's repository.

    Outcomes: the close or the withdrawal recorded for the repository the store has the tag in;
    Failure where --repository names another repository than the tag's.
    """
    settings, repository = _of_tag(settings, tag, repository)
    branch = _branch(settings)
    folder = settings.folder
    if withdraw:
        if not by:
            raise Failure("Give --by, the person who withdraws the close")
        named = by
        _guard(settings, lambda: close.withdraw(settings, folder, tag, named, now(), dry_run))
        line = f"The close of {tag} on {branch} is withdrawn by {by}"
        return 0, "\n".join([line, *([DRY] if dry_run else [])])
    if not by or not reason:
        raise Failure("Give --by and --reason with the tag")
    decider, why = by, reason
    closed = _guard(
        settings,
        lambda: close.close(settings, folder, tag, decider, why, classification, now(), dry_run),
    )
    lines = [f"Release {tag} on {branch} is closed at commit {closed.commit[:8]}, by {by}"]
    if closed.acceptance:
        lines.append(f"The findings accepted at its audit are acceptance {closed.acceptance}")
    lines += (
        [DRY]
        if dry_run
        else [
            "Load the code, then write the decisions file and bring it to the integration branch: "
            + hint("cm governance decisions", repository)
        ]
    )
    return 0, "\n".join(lines)


def measured(
    settings: settings_module.Settings, tag: str | None, trend: bool, as_json: bool
) -> tuple[int, str]:
    """Print a release's governance measures, or the trend across the releases the store has."""
    _branch(settings)
    if trend:
        rows = _guard(settings, lambda: measures.trend(settings, settings.folder))
        return 0, table.render(rows, as_json=as_json)
    if not tag:
        raise Failure("Give a tag or --trend")
    named = tag
    rows = _guard(settings, lambda: measures.release(settings, settings.folder, named))
    if as_json:
        return 0, json.dumps(rows, indent=2)
    since = _guard(settings, lambda: audit.rows(settings, settings.folder, named, None).since)
    head = f"Governance measures of {tag} since {since or 'the start'}"
    return 0, "\n".join([head, table.render(rows)])


def decisions(
    settings: settings_module.Settings, repository: str = "", replacing: bool = False
) -> tuple[int, str]:
    """Write the decisions file a build reads, into the repository's clone where it is listed.

    Outcomes: `cm-decisions.json` at the top of the clone, with the step that brings it to the
    integration branch; without a clone, the file under output/decisions, in a folder of the
    repository's name for another code repository, with where it belongs. Refused where the
    clone's file has a decision the workspace lacks, unless replacing.
    """
    _branch(settings)
    branch = settings.integration_branch
    clone = Path(settings.code_clone) if settings.code_clone else None
    if clone is None or not clone.is_dir():
        path = _guard(settings, lambda: settle.export(settings, settings.folder, now(), repository))
        name = settings.repository or "the repository"
        return 0, "\n".join(
            [
                f"Decisions file: {path}",
                f"Copy it to the top of the repository, as {settle.IN_A_BUILD} in a clone of"
                f" {name}, and bring it to {branch} by a pull request. With the clone listed"
                f" under clones in {settings_module.LOCAL_FILE}, the kit writes it there itself",
            ]
        )
    target = clone / settle.IN_A_BUILD
    earlier = _earlier(target)
    draft = clone / f".{settle.IN_A_BUILD}.new"
    _guard(settings, lambda: settle.export(settings, settings.folder, now(), repository, draft))
    lost = (
        []
        if earlier is None or replacing
        else settle.missing(earlier, json.loads(draft.read_text()))
    )
    if lost:
        draft.unlink()
        raise Failure(
            f"{target} has {', '.join(lost)}, which this workspace has not recorded."
            " Record each, or write over the file with --replace where it was withdrawn"
        )
    draft.replace(target)
    return 0, "\n".join(
        [
            f"Decisions file: {target}",
            f"Commit it on a branch named by the Feature's id, and bring it by a pull request"
            f" into {branch}. A build reads it there",
        ]
    )


def _earlier(path: Path) -> dict[str, Any] | None:
    """Return the decisions file already at the path; None where there is none or it is not one."""
    if not path.is_file():
        return None
    try:
        found = json.loads(path.read_text(encoding="utf-8-sig"))
    except (ValueError, OSError):
        return None
    return found if isinstance(found, dict) else None
