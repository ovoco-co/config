"""What a trial's records state of each type, and the attributes they leave unstated."""

from dataclasses import dataclass, field

from cmdbkit.model import Model
from cmdbkit.records.check import stated
from cmdbkit.records.files import Found


@dataclass(frozen=True)
class Gaps:
    """A type's count of trial records, and each attribute's count of records that state it."""

    type: str
    records: int
    counts: dict[str, int] = field(default_factory=dict)

    def unstated(self) -> list[str]:
        """Return the attributes no record states, or none where the type has no records."""
        return [a for a, n in self.counts.items() if n == 0] if self.records else []


def gaps_of(model: Model, found: Found, types: list[str]) -> list[Gaps]:
    """Return each named type's gaps, an empty list counting as not stated."""
    result = []
    for type_name in types:
        records = found.records.get(type_name, [])
        counts = {
            attribute: sum(1 for r in records if stated(r.get(attribute)))
            for attribute in sorted(model.attributes.get(type_name, {}))
        }
        result.append(Gaps(type_name, len(records), counts))
    return result


def lines_of(gaps: list[Gaps]) -> list[str]:
    """Return the gaps for a person: per type, the unstated attributes first, then the counts."""
    lines = []
    for found in gaps:
        if not found.records:
            lines.append(f"{found.type}: no trial records")
            continue
        lines.append(f"{found.type}: {found.records} record{'s' if found.records > 1 else ''}")
        if found.unstated():
            lines.append(f"  not stated: {', '.join(found.unstated())}")
        lines += [f"  {a}: {n} of {found.records}" for a, n in found.counts.items() if n]
    return lines
