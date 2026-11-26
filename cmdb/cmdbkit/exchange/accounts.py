"""The accounts cm-kit exports, compared with the person records, and the records to propose."""

import csv
import io
from dataclasses import dataclass, field

from cmdbkit import settings
from cmdbkit.records.files import Record

ACCOUNT_FILE, MEMBER_FILE = "account.csv", "group_member.csv"
ACCOUNT_FIELDS, MEMBER_FIELDS = ["unique_name", "display_name"], ["group_name", "unique_name"]
PERSON, ACCESS = "Actual Person", "Account Access"
BUILD = "build"


@dataclass(frozen=True)
class Account:
    """One exported account: its unique name, its display name, and its row in the file."""

    unique_name: str
    display_name: str
    row: int

    @property
    def domain(self) -> str:
        """Return the part before the backslash, or nothing where there is none."""
        return self.unique_name.rpartition("\\")[0]

    @property
    def sign_in(self) -> str:
        """Return the part after the backslash, or the whole name where there is none."""
        return self.unique_name.rpartition("\\")[2]


@dataclass
class Proposal:
    """The records to propose, and what the comparison found besides."""

    persons: list[Record] = field(default_factory=list)
    accesses: list[Record] = field(default_factory=list)
    sources: dict[str, dict[str, str]] = field(default_factory=lambda: {PERSON: {}, ACCESS: {}})
    for_known: list[str] = field(default_factory=list)
    recorded: list[tuple[str, str, str]] = field(default_factory=list)
    left: list[tuple[str, str]] = field(default_factory=list)
    groups: dict[str, list[str]] = field(default_factory=dict)
    absent: list[tuple[str, str, str]] = field(default_factory=list)


def rows_of(text: str, file: str, fields: list[str]) -> list[list[str]]:
    """Return a record file's rows under its first line, refusing another first line."""
    rows = [r for r in csv.reader(io.StringIO(text, newline="")) if r]
    if not rows or rows[0] != fields:
        raise settings.Refused(f"{file}: its first line is not {','.join(fields)}")
    return [r + [""] * (len(fields) - len(r)) for r in rows[1:]]


def read_accounts(text: str) -> list[Account]:
    """Return the accounts of an account file, each with its row counted from the first line."""
    rows = rows_of(text, ACCOUNT_FILE, ACCOUNT_FIELDS)
    return [Account(r[0], r[1], n) for n, r in enumerate(rows, start=2) if r[0]]


def read_members(text: str) -> dict[str, list[str]]:
    """Return each account's groups from a group member file, by the account's unique name."""
    groups: dict[str, list[str]] = {}
    for group, unique_name in (r[:2] for r in rows_of(text, MEMBER_FILE, MEMBER_FIELDS)):
        groups.setdefault(unique_name.casefold(), []).append(group)
    return groups


def stated(record: Record, attribute: str) -> str:
    """Return a record's text value without regard to capitals, or nothing."""
    return str(record.get(attribute) or "").strip().casefold()


def access_of(account: Account, accesses: list[Record]) -> tuple[Record, str] | None:
    """Return the Account Access that names an account, with the attributes that matched.

    The sign-in name is the record's accountName, or its Name where it states none. A record
    that states a domain matches that domain alone.
    """
    for record in accesses:
        name = stated(record, "accountName") or stated(record, "Name")
        domain = stated(record, "domain")
        if account.sign_in.casefold() in (name, name.rpartition("\\")[2]):
            if domain == account.domain.casefold() and domain:
                return record, "domain and accountName"
            if not domain:
                return record, "accountName"
    return None


def absent_of(accounts: list[Account], records: dict[str, list[Record]], day: str) -> list[Record]:
    """Return the persons' Account Access records of the export's domains the export lacks.

    A record whose expirationDate is that day or before it has ended, and is left out.
    """
    exported = {a.unique_name.casefold() for a in accounts}
    domains = {a.domain.casefold() for a in accounts if a.domain}
    persons = {stated(p, "Name") for p in records.get(PERSON, [])}
    return [
        r
        for r in records.get(ACCESS, [])
        if stated(r, "domain") in domains
        and stated(r, "accountFor") in persons
        and f"{stated(r, 'domain')}\\{stated(r, 'accountName') or stated(r, 'Name')}"
        not in exported
        and not ("" < str(r.get("expirationDate") or "") <= day)
    ]


def proposed(
    accounts: list[Account],
    groups: dict[str, list[str]],
    records: dict[str, list[Record]],
    day: str,
) -> Proposal:
    """Return the person records to propose for the exported accounts.

    An account has one of these outcomes.

    - Left: a build service's account, which is no person's.
    - Recorded: an Account Access names it, and nothing is proposed.
    - Access alone: an Actual Person has its display name as Name, and an Account Access for
      that person is proposed.
    - Person and access: no record has it, and an Actual Person and an Account Access are
      proposed.

    Each account's groups are reported, since no attribute of the model keeps a group.
    """
    found = Proposal()
    persons = {stated(p, "Name"): str(p.get("Name")) for p in records.get(PERSON, [])}
    for account in accounts:
        found.groups[account.unique_name] = sorted(groups.get(account.unique_name.casefold(), []))
        if account.domain.casefold() == BUILD:
            found.left.append((account.unique_name, "a build service's account"))
            continue
        matched = access_of(account, records.get(ACCESS, []))
        if matched:
            found.recorded.append((account.unique_name, str(matched[0].get("Name")), matched[1]))
            continue
        display = account.display_name.strip() or account.sign_in
        source = f"{ACCOUNT_FILE}, row {account.row}"
        if display.casefold() in persons:
            found.for_known.append(account.unique_name)
        else:
            persons[display.casefold()] = display
            found.persons.append({"Name": display})
            found.sources[PERSON][display] = source
        access: Record = {"Name": account.unique_name, "accountFor": persons[display.casefold()]}
        if account.domain:
            access["domain"] = account.domain
        access["accountName"] = account.sign_in
        found.accesses.append(access)
        found.sources[ACCESS][account.unique_name] = source
    found.absent = [
        (
            str(r.get("Name")),
            f"{r.get('domain')}\\{r.get('accountName') or r.get('Name')}",
            str(r.get("accountFor")),
        )
        for r in absent_of(accounts, records, day)
    ]
    return found
