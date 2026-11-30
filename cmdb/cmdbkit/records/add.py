"""A person's decisions from their files, entered by adding records only."""

import json
import os
from collections.abc import Collection
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from cmdbkit.model import Model
from cmdbkit.records import check, files
from cmdbkit.records.files import Found, Record, Unreadable
from cmdbkit.tables.plan import kind_of, targets_of, typed_of

WRITTEN = "AsWritten"
KEYS = ("name", "type", "recorded", "recordedBy", "attributes")
# The numbers people type, unique in the database outside one chain of records.
NUMBERS = {"Acceptance": "acceptanceNumber", "Transfer": "reference"}
RECORDED_ORIGIN = "Recorded"
RESULTS = ("added", "unchanged", "refused")


@dataclass(frozen=True)
class Decision:
    """One decision file: its file name, the record's Name and type, who recorded it and when,
    its attributes, and a received transfer's items."""

    file: str
    name: str
    type: str
    recorded: str
    recorded_by: str
    attributes: dict[str, Any]
    items: list[dict[str, Any]] = field(default_factory=list)


@dataclass(frozen=True)
class Outcome:
    """What the add did with one file: added, unchanged, or refused, and why it refused."""

    file: str
    type: str
    name: str
    result: str
    reason: str = ""


@dataclass(frozen=True)
class Unresolved:
    """A written value that matched no record, kept as text."""

    file: str
    attribute: str
    value: str
    target: str


@dataclass
class Planned:
    """Each file's outcome, the values left as text, and the records to add by type."""

    outcomes: list[Outcome] = field(default_factory=list)
    unresolved: list[Unresolved] = field(default_factory=list)
    added: dict[str, list[Record]] = field(default_factory=dict)

    @property
    def code(self) -> int:
        """Return 0 when each file went in or was unchanged and each value resolved, else 1."""
        refused = any(o.result == "refused" for o in self.outcomes)
        return 1 if refused or self.unresolved else 0


def decision_of(path: Path) -> Decision:
    """Return a file's decision, refusing a file that is not one, with the reason."""
    stated = files.parsed(path)
    if not isinstance(stated, dict) or [k for k in KEYS if k not in stated]:
        lacking = [k for k in KEYS if not isinstance(stated, dict) or k not in stated]
        raise Unreadable(f"not a decision file: it lacks {', '.join(lacking)}")
    if not isinstance(stated["attributes"], dict):
        raise Unreadable("not a decision file: its attributes are not an object")
    items = stated.get("items", [])
    if not isinstance(items, list) or any(not isinstance(i, dict) for i in items):
        raise Unreadable("not a decision file: its items are not a list of objects")
    return Decision(
        path.name,
        str(stated["name"]),
        str(stated["type"]),
        str(stated["recorded"]),
        str(stated["recordedBy"]),
        dict(stated["attributes"]),
        list(items),
    )


def read_folder(folder: Path) -> tuple[list[Decision], list[Outcome]]:
    """Return the decisions of a folder's JSON files, and a refusal for each other file."""
    if not folder.is_dir():
        raise Unreadable(f"No folder of decision files: {folder}")
    read, refused = [], []
    for path in sorted(folder.glob("*.json")):
        try:
            read.append(decision_of(path))
        except Unreadable as error:
            refused.append(
                Outcome(path.name, "", "", "refused", str(error).removeprefix(f"{path}: "))
            )
    return read, refused


def record_of(found: Decision, attributes: Collection[str] | None = None) -> Record:
    """Return the record a decision file states, before its written values are resolved.

    Outcomes: the record, with its recording where its type has the attributes for it, or where
    no type's attributes are given.
    """
    record: Record = {"Name": found.name, **found.attributes}
    for name, value in (("recordedAt", found.recorded), ("recordedByAsWritten", found.recorded_by)):
        if attributes is None or name in attributes:
            record[name] = value
    return record


def items_of(found: Decision) -> dict[str, list[Record]]:
    """Return the Transfer Item and Transfer Verification a received transfer gives each file."""
    made: dict[str, list[Record]] = {}
    for item in found.items:
        path = str(item.get("path", ""))
        name = f"{found.name}: {path}"
        made.setdefault("Transfer Item", []).append(
            {
                "Name": name,
                "transfer": found.name,
                "itemAsStated": path,
                "size": str(item.get("size", "")),
            }
        )
        made.setdefault("Transfer Verification", []).append(
            {
                "Name": name,
                "transfer": found.name,
                "sourceHash": item.get("sourceHash"),
                "destinationHash": item.get("destinationHash"),
                "hashAlgorithm": "SHA-256",
                "outcome": item.get("result"),
            }
        )
    return {
        t: [{k: v for k, v in r.items() if v not in (None, "")} for r in rs]
        for t, rs in made.items()
    }


def same(value: Any) -> Any:
    """Return a value as the add compares it: a flag as true or false, a list item by item, and
    anything else as text."""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, list):
        return [same(v) for v in value]
    return None if value in (None, "", []) else str(value)


def differs(own: Record, held: Record) -> list[str]:
    """Return the attributes of a file's own record whose values the record on file states
    otherwise."""
    return sorted(a for a, v in own.items() if same(v) != same(held.get(a)))


def account_of(text: str, records: dict[str, list[Record]]) -> str | None:
    """Return the person a `<domain>\\<name>` account belongs to, through Account Access."""
    domain, _, account = text.rpartition("\\")
    for access in records.get("Account Access", []):
        if (
            str(access.get("domain", "")).casefold() == domain.casefold()
            and str(access.get("accountName", "")).casefold() == account.casefold()
            and domain
        ):
            typed, bare = typed_of(
                str(access.get("accountFor", "")), ["Actual Person", "Actual Resource"]
            )
            if typed in (None, "Actual Person") and bare in {
                str(p["Name"]) for p in records.get("Actual Person", [])
            }:
                return bare
    return None


def branch_of(text: str, records: dict[str, list[Record]]) -> str | None:
    """Return the Controlled Branch whose repository and branch name, joined by a slash, are the
    text."""
    return next(
        (
            str(b["Name"])
            for b in records.get("Controlled Branch", [])
            if f"{b.get('repository')}/{b.get('branchName')}" == text
        ),
        None,
    )


def resolved(target: str, text: str, records: dict[str, list[Record]]) -> str | None:
    """Return the Name of the record a written value names, or None where none matches."""
    if target == "Actual Person":
        return account_of(text, records)
    if target == "Controlled Branch":
        return branch_of(text, records)
    return next(
        (
            str(r["Name"])
            for r in records.get(target, [])
            if str(r["Name"]).casefold() == text.casefold()
        ),
        None,
    )


def resolve(
    model: Model, found: Decision, record: Record, records: dict[str, list[Record]]
) -> tuple[Record, list[Unresolved]]:
    """Return the record with each written value's reference set where it resolves, and the values
    that matched nothing."""
    out, left = dict(record), []
    attributes = model.attributes[found.type]
    for attribute, value in record.items():
        base = attribute.removesuffix(WRITTEN)
        if base == attribute or base in record or base not in attributes or not value:
            continue
        definition = attributes[base]
        if kind_of(definition) != "reference":
            continue
        target = targets_of(definition)[0]
        name = resolved(target, str(value), records)
        if name is None:
            left.append(Unresolved(found.file, attribute, str(value), target))
        else:
            out[base] = name
    return out, left


def ordered(model: Model, decisions: list[Decision]) -> list[Decision]:
    """Return the decisions, each after the decisions of the run its references name, else in the
    order given. Decisions that name each other come last, in the order given."""
    by_name = {(d.type, d.name): d for d in decisions}
    placed: list[Decision] = []
    done: set[tuple[str, str]] = set()
    waiting = list(decisions)
    while waiting:
        ready = next(
            (d for d in waiting if not {(n.type, n.name) for n in needs(model, d, by_name)} - done),
            None,
        )
        if ready is None:
            return placed + waiting
        placed.append(ready)
        done.add((ready.type, ready.name))
        waiting.remove(ready)
    return placed


def needs(
    model: Model, found: Decision, by_name: dict[tuple[str, str], Decision]
) -> list[Decision]:
    """Return the decisions of the run a decision's references name."""
    named = []
    for attribute, value in found.attributes.items():
        definition = model.attributes.get(found.type, {}).get(attribute)
        if definition is None or kind_of(definition) not in ("reference", "references"):
            continue
        for each in value if isinstance(value, list) else [value]:
            for target in targets_of(definition):
                other = by_name.get((target, str(each)))
                if other is not None and other is not found:
                    named.append(other)
    return named


def root_of(type_name: str, name: str, records: dict[str, list[Record]]) -> str:
    """Return the first record of the chain a record is part of, by its `supersedes`."""
    by_name = {str(r["Name"]): r for r in records.get(type_name, [])}
    seen = {name}
    while (earlier := by_name.get(name, {}).get("supersedes")) and str(earlier) not in seen:
        name = str(earlier)
        seen.add(name)
    return name


def number_fault(type_name: str, record: Record, records: dict[str, list[Record]]) -> str | None:
    """Return why a record's number cannot go in: a record outside its chain has it."""
    attribute = NUMBERS.get(type_name)
    number = record.get(attribute or "")
    if not attribute or not number:
        return None
    pool = {**records, type_name: [*records.get(type_name, []), record]}
    mine = root_of(type_name, str(record["Name"]), pool)
    for other in records.get(type_name, []):
        if (
            str(other.get(attribute)) == str(number)
            and other["Name"] != record["Name"]
            and root_of(type_name, str(other["Name"]), pool) != mine
        ):
            return f"the number {number} is {other['Name']}'s"
    return None


def faults_of(
    model: Model, type_name: str, record: Record, records: dict[str, list[Record]]
) -> list[str]:
    """Return what the record check finds in a record among the records it joins."""
    names = check.names_in(
        Found(records={**records, type_name: [*records.get(type_name, []), record]})
    )
    found = check.shape_of(model, type_name, record) + check.references_of(
        model, type_name, record, names
    )
    return [f"{f.rule} {f.detail}".strip() for f in found]


def planned(model: Model, existing: dict[str, list[Record]], decisions: list[Decision]) -> Planned:
    """Return what the add does with each decision against the records on file."""
    result = Planned()
    records = {t: list(r) for t, r in existing.items()}
    refused: set[tuple[str, str]] = set()
    by_name = {(d.type, d.name): d for d in decisions}
    for found in ordered(model, decisions):

        def refuse(reason: str, found: Decision = found) -> None:
            refused.add((found.type, found.name))
            result.outcomes.append(Outcome(found.file, found.type, found.name, "refused", reason))

        if found.type not in model.attributes:
            refuse(f"the model has no type {found.type}")
            continue
        blocked = [d.name for d in needs(model, found, by_name) if (d.type, d.name) in refused]
        if blocked:
            refuse(f"it names {', '.join(blocked)}, which was refused")
            continue
        own = record_of(found, model.attributes[found.type])
        held = next((r for r in records.get(found.type, []) if r["Name"] == found.name), None)
        if held is not None:
            wrong = differs(own, held)
            if wrong:
                refuse(
                    f"{found.type} {found.name} is on file with other values: {', '.join(wrong)}"
                )
            else:
                result.outcomes.append(Outcome(found.file, found.type, found.name, "unchanged"))
            continue
        if "decisionOrigin" in model.attributes[found.type]:
            own.setdefault("decisionOrigin", RECORDED_ORIGIN)
        record, left = resolve(model, found, own, records)
        faults = faults_of(model, found.type, record, records)
        number = number_fault(found.type, record, records)
        if faults or number:
            refuse("; ".join([*faults, *([number] if number else [])]))
            continue
        made = {found.type: [record], **items_of(found)}
        item_faults = [
            f
            for type_name, listed in made.items()
            if type_name != found.type
            for each in listed
            for f in faults_of(
                model,
                type_name,
                each,
                {**records, found.type: [*records.get(found.type, []), record]},
            )
        ]
        if item_faults:
            refuse("; ".join(item_faults))
            continue
        for type_name, listed in made.items():
            records.setdefault(type_name, []).extend(listed)
            result.added.setdefault(type_name, []).extend(listed)
        result.unresolved += left
        result.outcomes.append(Outcome(found.file, found.type, found.name, "added"))
    return result


def write_together(folder: Path, contents: dict[str, list[Record]]) -> None:
    """Write each type's data file whole, all of them or none: each to a file beside it first,
    then each put in place."""
    written: list[tuple[Path, Path]] = []
    try:
        for type_name, records in contents.items():
            path = folder / files.file_of(type_name)
            beside = path.with_name(path.name + ".adding")
            beside.write_text(
                json.dumps(records, indent=2, ensure_ascii=False) + "\n",
                encoding="utf-8",
                newline="\n",
            )
            written.append((beside, path))
    except OSError:
        for beside, _ in written:
            beside.unlink(missing_ok=True)
        for type_name in contents:
            (folder / (files.file_of(type_name) + ".adding")).unlink(missing_ok=True)
        raise
    for beside, path in written:
        os.replace(beside, path)
