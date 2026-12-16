"""In-memory records for unit tests, with a count of the commits asked for."""

from cmkit.database.code import MemoryCode
from cmkit.database.fact_rows import MemoryFactRows
from cmkit.database.load_runs import MemoryLoadRuns
from cmkit.database.tags import MemoryTags
from cmkit.database.work_items import MemoryWorkItems
from fakes.acceptances import FakeAcceptances
from fakes.closed_releases import FakeClosedReleases
from fakes.cmdb import FakeCmdb
from fakes.commit_flags import FakeCommitFlags
from fakes.controls import FakeControls
from fakes.document_checksums import FakeDocumentChecksums
from fakes.excerpt_marks import FakeExcerptMarks
from fakes.findings import FakeFindings
from fakes.problem_declarations import FakeProblemDeclarations
from fakes.release_decisions import FakeReleaseDecisions
from fakes.transfers import FakeReceipts, FakeTransfers


class FakeRecords:
    """Fake repositories, and the number of times the code under test committed."""

    def __init__(self) -> None:
        self.acceptances = FakeAcceptances()
        self.controls = FakeControls()
        self.closed_releases = FakeClosedReleases()
        self.findings = FakeFindings()
        self.commit_flags = FakeCommitFlags()
        self.release_decisions = FakeReleaseDecisions()
        self.problem_declarations = FakeProblemDeclarations()
        self.transfers = FakeTransfers()
        self.receipts = FakeReceipts()
        self.excerpt_marks = FakeExcerptMarks()
        self.cmdb = FakeCmdb()
        self.document_checksums = FakeDocumentChecksums()
        self.work_items = MemoryWorkItems()
        self.load_runs = MemoryLoadRuns()
        self.code = MemoryCode()
        # one collection's code facts in memory: a test's or a build's, whichever it names
        self.code_in = lambda collection: self.code
        self.work_items_in = lambda collection: self.work_items
        self.tags = MemoryTags()
        self.facts = MemoryFactRows()
        self.commits = 0
        self.rollbacks = 0

    def commit(self) -> None:
        self.commits += 1

    def rollback(self) -> None:
        self.rollbacks += 1
