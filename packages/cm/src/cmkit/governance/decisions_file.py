"""The decisions file's records: what a build reads in place of the CM database.

A build agent may not reach the CM database. `cm governance decisions` writes the integration
branch's decisions to `cm-decisions.json` on that branch, `cm pipeline decisions` takes the
file into the build's folder, and the gate reads its decisions through these records. They're
read-only: a build records no decision.
"""

from typing import Any

from cmkit.database.acceptances import Acceptance, Covered
from cmkit.database.closed_releases import ClosedRelease
from cmkit.database.cmdb import NoCmdb
from cmkit.database.code import MemoryCode
from cmkit.database.commit_flags import CommitFlag
from cmkit.database.controls import Control
from cmkit.database.document_checksums import DocumentChecksums
from cmkit.database.excerpt_marks import ExcerptMarks
from cmkit.database.fact_rows import MemoryFactRows
from cmkit.database.findings import Finding
from cmkit.database.load_runs import MemoryLoadRuns
from cmkit.database.problem_declarations import ProblemDeclaration
from cmkit.database.release_decisions import BASELINE_CONFIRMED, ReleaseDecision
from cmkit.database.tags import MemoryTags
from cmkit.database.transfers import Receipts, Transfers
from cmkit.database.work_items import MemoryWorkItems
from cmkit.errors import Failure

ACCEPTANCE_FIELDS = (
    "classification",
    "description",
    "justification",
    "effectivity",
    "until",
    "limitations",
    "cause",
    "action",
    "owner",
    "due",
    "closure",
    "proposed_by",
    "proposed_at",
    "evidence",
    "disposition",
    "decided_by",
    "decided_at",
    "decision_reason",
    "withdrawn_by",
    "withdrawn_at",
    "closed_by",
    "closed_at",
    "closed_reason",
    "due_note",
)


class ReadOnly(Failure):
    """A build tried to record a decision; decisions are recorded in a workspace."""


class FileAcceptances:
    """The acceptances the decisions file gives for its repository's integration branch."""

    def __init__(
        self,
        repository: str,
        branch: str,
        given: list[dict[str, Any]],
        accepted: list[dict[str, Any]],
    ) -> None:
        """Keep the file's acceptances, each with the approvals the file's accepted list gives."""
        approvals = {(a.get("acceptance") or "", a["commit"]): a for a in accepted}
        self._repository, self._branch = repository, branch
        self._held = [
            Acceptance(
                repository,
                branch,
                str(record["id"]),
                **_fields(record),
                commits=[
                    _covered(c, approvals.get((str(record["id"]), c))) for c in record["commits"]
                ],
            )
            for record in given
        ]

    def _ours(self, repository: str, branch: str) -> bool:
        return (repository.casefold(), branch.casefold()) == (
            self._repository.casefold(),
            self._branch.casefold(),
        )

    def next_id(self) -> str:
        """Refuse: a build proposes no acceptance."""
        raise ReadOnly("A build records no acceptance; propose it in a workspace")

    def on_branch(self, repository: str, branch: str) -> list[Acceptance]:
        """Return the file's acceptances, where it's the file of this repository's branch."""
        return list(self._held) if self._ours(repository, branch) else []

    def get(self, repository: str, branch: str, acceptance_id: str) -> Acceptance | None:
        """Return one of the file's acceptances, or None."""
        found = [a for a in self.on_branch(repository, branch) if a.acceptance_id == acceptance_id]
        return found[0] if found else None

    def add(self, acceptance: Acceptance) -> None:
        """Refuse: a build records no acceptance."""
        raise ReadOnly("A build records no acceptance; propose it in a workspace")

    def update(self, acceptance: Acceptance) -> None:
        """Refuse: a build records no decision."""
        raise ReadOnly("A build records no decision; decide it in a workspace")


def _fields(record: dict[str, Any]) -> dict[str, Any]:
    """Return the acceptance fields the file's record gives."""
    return {k: record[k] for k in ACCEPTANCE_FIELDS if record.get(k) is not None}


def _covered(commit: str, approval: dict[str, Any] | None) -> Covered:
    if approval is None:
        return Covered(commit)
    return Covered(
        commit,
        reason=str(approval.get("reason") or ""),
        accepted_by=approval.get("by"),
        accepted_at=approval.get("at"),
    )


class FileControls:
    """The control day the decisions file gives, read-only."""

    def __init__(self, repository: str, branch: str, day: dict[str, Any] | None) -> None:
        """Keep the file's control day, as `cm governance decisions` wrote it, or None."""
        self._held = (
            Control(
                repository,
                branch,
                day["day"],
                decided_by=day.get("by"),
                reason=day.get("reason"),
                recorded_at=day.get("at"),
                plan=day.get("plan") or None,
            )
            if day
            else None
        )

    def get(self, repository: str, branch: str) -> Control | None:
        """Return the file's control day when the branch is the file's, else None."""
        held = self._held
        if held and (repository.casefold(), branch.casefold()) == (
            held.repository.casefold(),
            held.branch.casefold(),
        ):
            return held
        return None

    def put(self, control: Control) -> None:
        """Refuse: a build records no control day."""
        raise ReadOnly("A build records no control day; record it in a workspace")


CLOSE_FIELDS = (
    "decided_by",
    "reason",
    "acceptance_id",
    "recorded_at",
    "withdrawn_by",
    "withdrawn_at",
)


class FileClosedReleases:
    """The closed releases the decisions file gives, read-only."""

    def __init__(self, repository: str, branch: str, closes: list[dict[str, Any]]) -> None:
        """Keep the file's closes, as `cm governance decisions` wrote them."""
        self._line = (repository.casefold(), branch.casefold())
        self._held = sorted(
            (
                ClosedRelease(
                    repository,
                    branch,
                    str(c["tag"]),
                    commit_id=c.get("commit"),
                    **{k: c.get(k) or None for k in CLOSE_FIELDS},
                )
                for c in closes
            ),
            key=lambda c: (c.recorded_at or "", c.tag),
        )

    def get(self, repository: str, branch: str, tag: str) -> ClosedRelease | None:
        """Return the file's close of the tag, when the branch is the file's."""
        return next(
            (c for c in self.on_branch(repository, branch) if c.tag.casefold() == tag.casefold()),
            None,
        )

    def on_branch(self, repository: str, branch: str) -> list[ClosedRelease]:
        """Return the file's closes when the branch is the file's, else none."""
        return list(self._held) if (repository.casefold(), branch.casefold()) == self._line else []

    def in_repository(self, repository: str) -> list[ClosedRelease]:
        """Return the file's closes when the repository is the file's, else none."""
        return list(self._held) if repository.casefold() == self._line[0] else []

    def put(self, closed: ClosedRelease) -> None:
        """Refuse: a build closes no release."""
        raise ReadOnly("A build closes no release; close it in a workspace")


FINDING_FIELDS = ("owner", "due", "accepted_by", "accepted_at", "reason", "updated_at")


class FileFindings:
    """The findings the decisions file gives, release by release, read-only."""

    def __init__(self, repository: str, releases: list[dict[str, Any]]) -> None:
        """Keep the file's finding records, as `cm governance decisions` wrote them."""
        self._repository = repository
        self._held = sorted(
            (
                Finding(
                    repository,
                    str(release["tag"]),
                    str(f["commit_id"]),
                    **{k: f.get(k) or None for k in FINDING_FIELDS},
                )
                for release in releases
                for f in release.get("findings") or []
            ),
            key=lambda f: (f.tag, f.finding),
        )

    def _ours(self, repository: str) -> bool:
        return repository.casefold() == self._repository.casefold()

    def get(self, repository: str, tag: str, finding: str) -> Finding | None:
        """Return the file's record of the finding, or None."""
        return next((f for f in self.of_release(repository, tag) if f.finding == finding), None)

    def of_release(self, repository: str, tag: str) -> list[Finding]:
        """Return the file's records of the release, when the repository is the file's."""
        return [f for f in self._held if f.tag == tag] if self._ours(repository) else []

    def in_repository(self, repository: str) -> list[Finding]:
        """Return the file's records, when the repository is the file's."""
        return list(self._held) if self._ours(repository) else []

    def put(self, finding: Finding) -> None:
        """Refuse: a build records no finding."""
        raise ReadOnly("A build records no finding; record it in a workspace")


class FileReleaseDecisions:
    """The baseline confirmations the decisions file gives, read-only.

    The file carries each release's confirmation alone: a build checks the baseline, and
    promotes nothing and excepts no scan.
    """

    def __init__(self, repository: str, releases: list[dict[str, Any]]) -> None:
        """Keep the file's confirmations, as `cm governance decisions` wrote them."""
        self._repository = repository
        self._held = [
            ReleaseDecision(
                repository,
                str(release["tag"]),
                BASELINE_CONFIRMED,
                decided_by=held.get("by"),
                text=held.get("reason"),
                decided_at=held.get("at"),
                commit_id=held.get("commit"),
            )
            for release in sorted(releases, key=lambda r: str(r["tag"]))
            if (held := release.get("confirmation"))
        ]

    def _ours(self, repository: str) -> bool:
        return repository.casefold() == self._repository.casefold()

    def of_release(self, repository: str, tag: str) -> list[ReleaseDecision]:
        """Return the file's confirmation of the release, when the repository is the file's."""
        return [d for d in self.in_repository(repository) if d.tag == tag]

    def in_repository(self, repository: str) -> list[ReleaseDecision]:
        """Return the file's confirmations, when the repository is the file's."""
        return list(self._held) if self._ours(repository) else []

    def put(self, decision: ReleaseDecision) -> None:
        """Refuse: a build records no release decision."""
        raise ReadOnly("A build records no release decision; record it in a workspace")


class NoProblemDeclarations:
    """A build's problem declarations: none. The decisions file carries none, as before."""

    def of_release(self, repository: str, tag: str) -> list[ProblemDeclaration]:
        """Return none: a build reads no declaration."""
        return []

    def add(self, declaration: ProblemDeclaration) -> None:
        """Refuse: a build declares no problems."""
        raise ReadOnly("A build declares no problems; declare them in a workspace")

    def withdraw(self, declaration: ProblemDeclaration) -> None:
        """Refuse: a build declares no problems."""
        raise ReadOnly("A build declares no problems; declare them in a workspace")


class BuildCommitFlags:
    """The flags a build notes, kept for its command alone: a build's flags measure nothing."""

    def __init__(self) -> None:
        """Hold no flags yet."""
        self._held: dict[tuple[str, str, str], CommitFlag] = {}

    def on_branch(self, repository: str, branch: str) -> list[CommitFlag]:
        """Return the flags noted in this command on the branch."""
        line = (repository.casefold(), branch.casefold())
        return [f for k, f in sorted(self._held.items()) if k[:2] == line]

    def put(self, flag: CommitFlag) -> None:
        """Keep the flag until the command ends."""
        self._held[(flag.repository.casefold(), flag.branch.casefold(), flag.commit_id)] = flag


class FileRecords:
    """The decisions file's records, for the rest of a build's command."""

    def __init__(
        self,
        acceptances: FileAcceptances,
        controls: FileControls,
        closed_releases: FileClosedReleases,
        findings: FileFindings,
        release_decisions: FileReleaseDecisions,
    ) -> None:
        """Keep the file's repositories."""
        self.acceptances = acceptances
        self.controls = controls
        self.closed_releases = closed_releases
        self.findings = findings
        self.release_decisions = release_decisions
        self.commit_flags = BuildCommitFlags()
        self.problem_declarations = NoProblemDeclarations()
        self.cmdb = NoCmdb()
        # a build loads its facts from Azure DevOps into memory, for its run
        self.work_items = MemoryWorkItems()
        self.load_runs = MemoryLoadRuns()
        self.code = MemoryCode()
        # one collection's code facts in memory: a test's or a build's, whichever it names
        self.code_in = lambda collection: self.code
        self.work_items_in = lambda collection: self.work_items
        self.tags = MemoryTags()
        self.facts = MemoryFactRows()

    @property
    def transfers(self) -> Transfers:
        """Refuse: a build moves nothing between networks."""
        raise ReadOnly("A build records no transfer; record it in a workspace")

    @property
    def receipts(self) -> Receipts:
        """Refuse: a build receives no software."""
        raise ReadOnly("A build records no receipt; record it in a workspace")

    @property
    def excerpt_marks(self) -> ExcerptMarks:
        """Refuse: a build marks no component."""
        raise ReadOnly("A build marks no component; mark it in a workspace")

    @property
    def document_checksums(self) -> DocumentChecksums:
        """Refuse: a build registers no document."""
        raise ReadOnly("A build registers no document; register it in a workspace")

    def rollback(self) -> None:
        """Do nothing: a build's facts are in memory for its run, and nothing else is written."""

    def commit(self) -> None:
        """Do nothing: the file's records are read-only, so there's nothing to keep."""
