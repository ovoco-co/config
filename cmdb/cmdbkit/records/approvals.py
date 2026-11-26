"""Software approvals: the rules each keeps, and the report of those that lapse."""

import json
from dataclasses import asdict, dataclass
from datetime import date
from typing import Any

from cmdbkit.model import Model
from cmdbkit.records.files import Finding, Found, Record
from cmdbkit.tables.plan import typed_of

SOFTWARE_APPROVAL = "Software approval"
ENDED = frozenset({"expired", "revoked", "withdrawn"})
LISTED_STATES = frozenset({"proposed", "approved"})
SUBJECTS = ["Actual Resource", "Actual Enclave", "Version"]


@dataclass(frozen=True)
class Expiring:
    """One software approval that has lapsed or lapses within the window."""

    version: str
    software: str
    vendor: str
    official: str
    reference: str
    expires: str
    days_left: int
    baselines: tuple[str, ...]


@dataclass(frozen=True)
class Missing:
    """One version a baseline lists that has no software approval that stands."""

    version: str
    software: str
    baselines: tuple[str, ...]


def text(value: Any) -> str:
    """Return a single value as text, an empty string where it states none."""
    return value.strip() if isinstance(value, str) else ""


def names(value: Any) -> list[str]:
    """Return the Names a multiple reference lists, as a list or a semicolon string."""
    if isinstance(value, list):
        return [text(v) for v in value if text(v)]
    return [n.strip() for n in text(value).split(";") if n.strip()]


def is_software_approval(record: Record) -> bool:
    """Return whether an Authorization is a software approval."""
    return text(record.get("authorizationType")).casefold() == SOFTWARE_APPROVAL.casefold()


def versions_of(found: Found) -> dict[str, Record]:
    """Return the Versions by Name, case folded."""
    return {text(r.get("Name")).casefold(): r for r in found.records.get("Version", [])}


def subject_version(record: Record, versions: dict[str, Record]) -> str | None:
    """Return the Version a software approval's subject names, or None where it names none."""
    kind, name = typed_of(text(record.get("subject")), SUBJECTS)
    if kind not in (None, "Version"):
        return None
    held = versions.get(name.casefold())
    return text(held.get("Name")) if held else None


def findings(found: Found) -> list[Finding]:
    """Return a finding for each software approval of no version or with a value left out.

    Outcomes: `software approval of no version` where the subject is no Version; `software
    approval with no <value>` for each of the issue date, the expiration date, the reference,
    and the authorizing official left out.
    """
    versions = versions_of(found)
    result = []
    for record in found.records.get("Authorization", []):
        if not is_software_approval(record):
            continue
        name = text(record.get("Name"))
        if subject_version(record, versions) is None:
            result.append(
                Finding(
                    "Authorization",
                    name,
                    "software approval of no version",
                    f"subject: {text(record.get('subject'))}",
                )
            )
        for attribute, words in (
            ("issueDate", "issue date"),
            ("expirationDate", "expiration date"),
            ("reference", "reference"),
            ("authorizingOfficial", "authorizing official"),
        ):
            if not text(record.get(attribute)):
                result.append(Finding("Authorization", name, f"software approval with no {words}"))
    return result


def day_of(value: Any) -> date | None:
    """Return a stated day, or None where the value is no day."""
    try:
        return date.fromisoformat(text(value)[:10])
    except ValueError:
        return None


def latest_approvals(found: Found) -> dict[str, Record]:
    """Return, for each Version, its software approval with the latest expiration date."""
    versions = versions_of(found)
    latest: dict[str, Record] = {}
    for record in found.records.get("Authorization", []):
        if not is_software_approval(record):
            continue
        version = subject_version(record, versions)
        expires = day_of(record.get("expirationDate"))
        if version is None or expires is None:
            continue
        held = latest.get(version.casefold())
        if held is None or expires > (day_of(held.get("expirationDate")) or expires):
            latest[version.casefold()] = record
    return latest


def stands(record: Record, today: date) -> bool:
    """Return whether a software approval stands on the day: not ended, and not lapsed."""
    expires = day_of(record.get("expirationDate"))
    status = text(record.get("authorizationStatus")).casefold()
    return expires is not None and expires >= today and status not in ENDED


def baselines_naming(found: Found) -> dict[str, list[str]]:
    """Return, for each Version, the proposed or approved Baselines that list it."""
    listed: dict[str, list[str]] = {}
    for baseline in found.records.get("Baseline", []):
        if text(baseline.get("status")).casefold() not in LISTED_STATES:
            continue
        for version in names(baseline.get("componentInstances")):
            listed.setdefault(version.casefold(), []).append(text(baseline.get("Name")))
    return listed


def vendor_of(version: Record, software: dict[str, Record]) -> str:
    """Return the software's vendor, else the version's supplier."""
    held = software.get(text(version.get("of")).casefold(), {})
    return text(held.get("vendor")) or text(version.get("supplier"))


def expiring(model: Model, found: Found, today: date, days: int) -> list[Expiring]:
    """Return each software approval lapsed or lapsing within the days, soonest first.

    Outcomes: one row for each Version, from its approval with the latest expiration date; an
    approval with no expiration date is left out; a row lists the proposed or approved
    Baselines that name the Version.
    """
    del model
    versions = versions_of(found)
    software = {text(r.get("Name")).casefold(): r for r in found.records.get("Software", [])}
    listed = baselines_naming(found)
    rows = []
    for key, record in latest_approvals(found).items():
        expires = day_of(record.get("expirationDate"))
        if expires is None or (expires - today).days > days:
            continue
        version = versions[key]
        rows.append(
            Expiring(
                text(version.get("Name")),
                text(version.get("of")),
                vendor_of(version, software),
                text(record.get("authorizingOfficial")),
                text(record.get("reference")),
                expires.isoformat(),
                (expires - today).days,
                tuple(listed.get(key, [])),
            )
        )
    return sorted(rows, key=lambda r: (r.expires, r.version.casefold()))


def missing(model: Model, found: Found, today: date) -> list[Missing]:
    """Return each Version a proposed or approved Baseline lists with no approval that stands."""
    del model
    versions = versions_of(found)
    approved = latest_approvals(found)
    rows = []
    for key, baselines in baselines_naming(found).items():
        record = approved.get(key)
        if record is not None and stands(record, today):
            continue
        version = versions.get(key, {"Name": key})
        rows.append(Missing(text(version.get("Name")), text(version.get("of")), tuple(baselines)))
    return sorted(rows, key=lambda r: r.version.casefold())


def report(expiring_rows: list[Expiring], missing_rows: list[Missing] | None, as_json: bool) -> str:
    """Return the report for a person, or as JSON."""
    if as_json:
        found: dict[str, Any] = {"expiring": [asdict(r) for r in expiring_rows]}
        if missing_rows is not None:
            found["missing"] = [asdict(r) for r in missing_rows]
        return json.dumps(found, indent=2)
    lines = ["Version | Software | Vendor | Authorizing official | Reference | Expires | Days left"]
    lines += [
        f"{r.version} | {r.software} | {r.vendor} | {r.official} | {r.reference} | "
        f"{r.expires} | {r.days_left}" + (f" | {', '.join(r.baselines)}" if r.baselines else "")
        for r in expiring_rows
    ]
    if not expiring_rows:
        lines.append("No software approval lapses in the window")
    if missing_rows is not None:
        lines.append("Versions a baseline lists with no approval that stands:")
        lines += [f"{m.version} | {m.software} | {', '.join(m.baselines)}" for m in missing_rows]
        if not missing_rows:
            lines.append("None")
    return "\n".join(lines)
