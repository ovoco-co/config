"""The move of a workspace's records from its model to a new one, by the new model's map."""

import copy
import json
import re
import shutil
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from cmdbkit import settings
from cmdbkit.model import Model
from cmdbkit.records import files
from cmdbkit.records.files import Record
from cmdbkit.tables.plan import targets_of, typed_of
from cmdbkit.workbooks import teams

MAP = "move-map.json"
EMPTY: tuple[Any, ...] = (None, "", [])
Map = dict[str, Any]
Spec = dict[str, Any]
SECTIONS = (
    "Moved",
    "Written",
    "Mapped",
    "Typed",
    "Joined",
    "Filled",
    "Spelled",
    "Folded",
    "Kept",
    "Left out",
    "Differs",
    "Not placed",
)


@dataclass
class Moved:
    """The new model with what the move carried, each type's records, and the report."""

    structure: list[dict[str, Any]]
    attributes: dict[str, dict[str, Any]]
    records: dict[str, list[Record]]
    report: dict[str, list[str]]

    @property
    def count(self) -> int:
        """Return the number of records."""
        return sum(len(r) for r in self.records.values())


def read_map(folder: Path) -> Map:
    """Return the map in a model folder, refusing a folder that has none."""
    path = folder / MAP
    if not path.is_file():
        raise settings.Refused(f"{folder} has no {MAP}; name the folder of the new model")
    found: Map = files.parsed(path)
    return found


def map_faults(the_map: Map, old: Model, new: Model) -> list[str]:
    """Return a line for each type or attribute the map names that the models lack."""
    found = []
    for name, spec in the_map.get("types", {}).items():
        if name not in old.attributes:
            found.append(f"{name}: the old model has no such type")
            continue
        for sub in specs_in(spec):
            target = sub.get("to", name)
            if "to" in sub and target not in new.attributes:
                found.append(f"{name}: the new model has no type {target}")
            found += [
                f"{name}.{a}: the old model has no such attribute"
                for a in sub.get("attributes", {})
                if a not in old.attributes[name]
            ]
    return found


def specs_in(spec: Spec) -> list[Spec]:
    """Return a type's spec and each spec it gives by value."""
    by_value = spec.get("byValue", {})
    others = [*by_value.get("specs", {}).values(), by_value.get("otherwise", {})]
    return [spec, *(o for o in others if o)] if by_value else [spec]


def seeded_of(new: Model, lists: dict[str, list[Record]]) -> dict[str, list[Record]]:
    """Return the new model's list values for each list that names no record type."""
    held = set(lists)
    while True:
        naming = {
            t
            for t in held
            for d in new.attributes.get(t, {}).values()
            if targets_of(d) and not set(targets_of(d)) <= held
        }
        if not naming:
            return {t: lists[t] for t in lists if t in held}
        held -= naming


def lists_of(new: Model, folder: Path) -> dict[str, list[Record]]:
    """Return the values of each list type the new model's data folder states."""
    found = teams.load(new)
    return {
        t: files.parsed(folder / files.file_of(t))
        for t in new.types()
        if found.is_lookup(t) and (folder / files.file_of(t)).is_file()
    }


def values_of(value: Any) -> list[Any]:
    """Return a value as a list, a semicolon-joined text split into its values."""
    if value in EMPTY:
        return []
    if isinstance(value, list):
        return [v for v in value if v not in EMPTY]
    if isinstance(value, str) and ";" in value:
        return [v.strip() for v in value.split(";") if v.strip()]
    return [value]


def picked(context: dict[str, Any], names: str) -> Any:
    """Return the first value the context has of names joined by bars."""
    return next((context[n] for n in names.split("|") if context.get(n) not in EMPTY), None)


def filled(template: Any, context: dict[str, Any]) -> Any:
    """Return a template with each braced name replaced by its value, None where all are empty."""
    if not isinstance(template, str):
        return template
    whole = re.fullmatch(r"\{([^{}]+)\}", template)
    if whole:
        return picked(context, whole.group(1))
    parts = re.findall(r"\{([^{}]+)\}", template)
    if parts and all(picked(context, p) in EMPTY for p in parts):
        return None

    def one(match: re.Match[str]) -> str:
        value = picked(context, match.group(1))
        return "" if value in EMPTY else str(value)

    return re.sub(r"\{([^{}]+)\}", one, template)


def bare(value: Any) -> str:
    """Return a value's Name without its type, case folded."""
    text = str(value)
    return (
        text.split(": ", 1)[1].casefold() if re.match(r"^[A-Z][\w ]*: ", text) else text.casefold()
    )


class Mover:
    """The state of one move: the records so far, the writes waiting, and the report."""

    def __init__(
        self,
        old: Model,
        new: Model,
        seeded: dict[str, list[Record]],
        the_map: Map,
        workspace: str,
        known: dict[str, list[Record]] | None = None,
    ) -> None:
        """Start a move into the new model, its lists seeded.

        `known` gives records already in the new model, whose Names a reference is spelled by,
        and which a fill finds where the moved records have none.
        """
        self.old, self.new, self.map, self.workspace = old, new, the_map, workspace
        self.held = known or {}
        self.known = {
            t: {str(r["Name"]).casefold(): str(r["Name"]) for r in records if r.get("Name")}
            for t, records in self.held.items()
        }
        self.report: dict[str, list[str]] = defaultdict(list)
        self.out: dict[str, dict[str, Record]] = defaultdict(dict)
        self.origin: dict[tuple[str, str], str] = {}
        self.defaults: dict[tuple[str, str], set[str]] = defaultdict(set)
        self.hints: dict[tuple[str, str, str], str] = {}
        self.writes: list[tuple[str, Record, str, list[str]]] = []
        self.fills: list[tuple[Spec, dict[str, Any], str]] = []
        self.folds: list[tuple[str, Record, Spec]] = []
        self.sames: list[tuple[str, str, str, Any, str]] = []
        self.carried_types: dict[str, dict[str, Any]] = {}
        self.carried_attributes: dict[str, dict[str, Any]] = defaultdict(dict)
        self.moved: dict[tuple[str, str], int] = defaultdict(int)
        self.lists = {t for t in new.types() if self.is_list(new, t)}
        self.seeded = set(seeded)
        self.rename = {o: s["to"] for o, s in the_map["types"].items() if "to" in s}
        for t, records in seeded.items():
            for r in records:
                self.out[t][str(r["Name"]).casefold()] = dict(r)

    @staticmethod
    def is_list(found: Model, type_name: str) -> bool:
        """Return whether a type is filed under a branch of lists."""
        parents = {e["name"]: e.get("parent") for e in found.structure}
        name: Any = type_name
        while name:
            if "Lookup" in str(parents.get(name) or ""):
                return True
            name = parents.get(name)
        return False

    def attributes_of(self, type_name: str) -> dict[str, Any]:
        """Return a new type's attributes with those the move carried."""
        return {**self.new.attributes.get(type_name, {}), **self.carried_attributes[type_name]}

    def list_value(self, list_type: str, value: Any) -> Any:
        """Return a list value as the map rewrites it."""
        mapped = self.map.get("lists", {}).get(list_type, {})
        if isinstance(value, str) and value in mapped:
            shown = "no value" if mapped[value] in EMPTY else mapped[value]
            self.report["Mapped"].append(f"{list_type}: {value} -> {shown}")
            return mapped[value]
        return value

    def map_values(self, type_name: str, record: Record) -> None:
        """Rewrite the list values of a record's references."""
        attributes = self.attributes_of(type_name)
        for name, value in list(record.items()):
            definition = attributes.get(name) or {}
            for target in targets_of(definition):
                if target not in self.map.get("lists", {}):
                    continue
                new = [v for v in (self.list_value(target, v) for v in values_of(value)) if v]
                if not new:
                    del record[name]
                elif isinstance(value, list) or definition.get("max") == -1:
                    record[name] = new
                else:
                    record[name] = new[0]

    def coerce(self, type_name: str, record: Record) -> None:
        """Give each value the form its attribute keeps: a list, one Name, or a number."""
        attributes = self.attributes_of(type_name)
        for name, value in list(record.items()):
            definition = attributes.get(name)
            if not definition:
                continue
            many = definition.get("max") == -1
            if definition.get("type") == 1 and many and not isinstance(value, list):
                record[name] = values_of(value)
            elif definition.get("type") == 1 and not many and isinstance(value, list):
                record[name] = value[0] if len(value) == 1 else ";".join(map(str, value))
            elif definition.get("defaultTypeId") == 1 and str(value).strip().isdigit():
                record[name] = int(str(value).strip())

    def describe(self, record: Record, text: Any) -> None:
        """Add text to a record's description."""
        if text:
            old = record.get("description")
            record["description"] = f"{old} {text}" if old else str(text)

    def store(self, type_name: str, record: Record, source: str, defaults: list[str]) -> bool:
        """Keep a moved record, joining it to a record of its Name in a joined type."""
        key = str(record["Name"]).casefold()
        have = self.out[type_name].get(key)
        if have is None:
            self.out[type_name][key] = record
            self.origin[(type_name, key)] = source
            self.defaults[(type_name, key)] = set(defaults)
            return True
        if type_name not in self.map.get("sameName", []):
            first = self.origin[(type_name, key)]
            self.report["Not placed"].append(
                f"{type_name} {record['Name']}: from {first} and {source}"
            )
            return False
        given = self.defaults[(type_name, key)]
        for name, value in record.items():
            if name == "Name":
                continue
            if have.get(name) in EMPTY or (name in given and name not in defaults):
                have[name] = value
                given.discard(name)
            elif name == "description":
                if str(value) not in str(have[name]):
                    have[name] = f"{have[name]} {value}"
            elif name not in defaults and str(have[name]).casefold() != str(value).casefold():
                self.report["Differs"].append(
                    f"{type_name} {record['Name']}: {self.origin[(type_name, key)]} and {source} "
                    f"state {name} {have[name]!r} and {value!r}"
                )
        self.report["Joined"].append(
            f"{type_name} {record['Name']}: {self.origin[(type_name, key)]} and {source}"
        )
        return True

    def move_list_value(self, old_type: str, list_type: str, record: Record) -> None:
        """Move one value of a list, keeping the folder's own words and attributes."""
        name = self.list_value(list_type, record["Name"])
        if name in EMPTY:
            return
        have = self.out[list_type].get(str(name).casefold())
        if have is None:
            have = {"Name": name}
            self.out[list_type][str(name).casefold()] = have
            if list_type in self.seeded:
                self.report["Kept"].append(f"list value {list_type}: {name}")
        for key, value in record.items():
            if key == "Name" or value in EMPTY:
                continue
            if key == "description" and name == record["Name"]:
                have[key] = value
            elif key == "description":
                self.describe(have, f"{record['Name']}: {value}")
            elif have.get(key) in EMPTY:
                if key not in self.attributes_of(list_type):
                    self.carried_attributes[list_type][key] = copy.deepcopy(
                        self.old.attributes[old_type][key]
                    )
                have[key] = value

    def move_type(self, old_type: str, records: list[Record]) -> None:
        """Move every record of an old type by its spec."""
        base = self.map["types"].get(old_type)
        if base is None and old_type not in self.new.attributes:
            self.carried_types[old_type] = copy.deepcopy(self.old.attributes[old_type])
            self.report["Kept"].append(f"type {old_type}, with {len(records)} records")
        base = base or {}
        if "drop" in base:
            self.report["Left out"].append(f"{old_type}: {len(records)} records; {base['drop']}")
            return
        if "fold" in base:
            self.folds += [(old_type, r, base["fold"]) for r in records]
            return
        for record in records:
            spec = base
            if "byValue" in base:
                by = base["byValue"]
                chosen = by["specs"].get(str(record.get(by["attribute"])), by.get("otherwise", {}))
                spec = {**base, **chosen}
            self.move_record(old_type, spec, record)

    def move_record(self, old_type: str, spec: Spec, record: Record) -> None:
        """Move one record: its type, its values, and the records it writes."""
        new_type = spec.get("to", old_type)
        context: dict[str, Any] = {"workspace": self.workspace, **record}
        for key, rule in spec.get("derive", {}).items():
            context[key] = rule["map"].get(str(record.get(rule["from"])), rule.get("default"))
        if new_type in self.lists:
            self.move_list_value(old_type, new_type, record)
            return
        moved: Record = {
            "Name": filled(spec["name"], context) if "name" in spec else record["Name"]
        }
        key = str(moved["Name"]).casefold()
        renames = spec.get("attributes", {})
        for name, value in record.items():
            if name == "Name" or value in EMPTY:
                continue
            if name in spec.get("describe", {}):
                if value not in spec.get("carriedValues", {}).get(name, []):
                    self.describe(
                        moved, filled(spec["describe"][name], {**context, "value": value})
                    )
                continue
            if name in renames and renames[name] is None:
                continue
            new_name = renames.get(name, name)
            if new_type in self.new.attributes and new_name not in self.new.attributes[new_type]:
                if old_type != new_type:
                    self.report["Not placed"].append(
                        f"{old_type} {record['Name']}: {name} has no place in {new_type}"
                    )
                    continue
                self.carried_attributes[new_type][new_name] = self.old.attributes[old_type].get(
                    name, {}
                )
                self.report["Kept"].append(f"attribute {new_type}.{new_name}")
            given = spec.get("valueMap", {}).get(new_name, {})
            value = given.get(value, value) if isinstance(value, (str, bool)) else value
            many = (self.attributes_of(new_type).get(new_name) or {}).get("max") == -1
            if new_name in moved and many:
                moved[new_name] = values_of(moved[new_name]) + [
                    v for v in values_of(value) if v not in values_of(moved[new_name])
                ]
            else:
                moved[new_name] = value
            was = {
                self.rename.get(t, t)
                for t in targets_of(self.old.attributes[old_type].get(name) or {})
            }
            if len(was) == 1:
                self.hints[(new_type, key, new_name)] = was.pop()
        for name, target in spec.get("typed", {}).items():
            self.hints[(new_type, key, name)] = target
        set_by_map = []
        for name, template in spec.get("set", {}).items():
            value = filled(template, context)
            if value not in EMPTY and moved.get(name) in EMPTY:
                moved[name] = value
                set_by_map.append(name)
        if spec.get("append", {}).get("description"):
            self.describe(moved, filled(spec["append"]["description"], context))
        self.map_values(new_type, moved)
        self.coerce(new_type, moved)
        if not self.store(new_type, moved, old_type, set_by_map):
            return
        self.moved[(old_type, new_type)] += 1
        for name, path in spec.get("same", {}).items():
            if record.get(name) not in EMPTY:
                self.sames.append((new_type, key, name, record[name], path))
        context = {**context, "NewName": moved["Name"], "NewType": new_type}
        self.queue(old_type, spec, record, context)

    def from_values(self, old_type: str, rule: Spec, record: Record) -> list[Any]:
        """Return the values a write or a fill is made from, split where the rule says so."""
        source = rule.get("from")
        if not source:
            return [record["Name"]]
        value = record.get(source)
        definition = self.old.attributes[old_type].get(source) or {}
        many = definition.get("type") == 1 and definition.get("max") == -1
        if many or rule.get("each") or isinstance(value, list):
            return values_of(value)
        return [] if value in EMPTY else [value]

    def queue(self, old_type: str, spec: Spec, record: Record, context: dict[str, Any]) -> None:
        """Queue the fills and writes a moved record makes."""
        where = f"{old_type} {record['Name']}"
        for rule in spec.get("fill", []):
            for value in self.from_values(old_type, rule, record):
                self.fills.append((rule, {**context, "value": value}, f"{where}.{rule['from']}"))
        for rule in spec.get("write", []):
            if rule.get("whenAny") and not any(values_of(record.get(a)) for a in rule["whenAny"]):
                continue
            if rule.get("when") and not all(values_of(record.get(a)) for a in rule["when"]):
                continue
            if rule.get("unless") and any(values_of(record.get(a)) for a in rule["unless"]):
                continue
            for value in self.from_values(old_type, rule, record):
                each = {**context, "value": value}
                for part, source in rule.get("split", {}).items():
                    found = re.match(r"\s*([\d.]+)\s*(.*)", str(each.get(source) or ""))
                    each[f"{part}Number"] = found.group(1) if found else each.get(source)
                    each[f"{part}Unit"] = found.group(2) if found else ""
                values = {k: filled(v, each) for k, v in rule["values"].items()}
                written = {k: v for k, v in values.items() if v not in EMPTY}
                source = f"{where}.{rule.get('from') or 'Name'}"
                self.writes.append((rule["type"], written, source, rule.get("defaults", [])))

    def do_fills(self) -> None:
        """Set each fill's value on the records it finds, or write a record where none is."""
        for rule, context, source in self.fills:
            where = {k: str(filled(v, context)).casefold() for k, v in rule["where"].items()}
            found = [
                r
                for r in self.out[rule["type"]].values()
                if all(bare(r.get(k) or "") == v for k, v in where.items())
            ]
            if not found and any(
                all(bare(r.get(k) or "") == v for k, v in where.items())
                for r in self.held.get(rule["type"], [])
            ):
                continue
            if not found:
                otherwise = {k: filled(v, context) for k, v in rule["otherwise"].items()}
                self.writes.append((rule["type"], otherwise, source, []))
                continue
            for record in found:
                for name, template in rule["set"].items():
                    value = filled(template, context)
                    if value in EMPTY:
                        continue
                    if rule.get("add"):
                        have = values_of(record.get(name))
                        if value not in have:
                            record[name] = [*have, value]
                            self.report["Filled"].append(
                                f"{rule['type']} {record['Name']}.{name} += {value} from {source}"
                            )
                    elif record.get(name) in EMPTY:
                        record[name] = value
                        self.report["Filled"].append(
                            f"{rule['type']} {record['Name']}.{name} = {value} from {source}"
                        )
                    elif bare(record[name]) != bare(value):
                        self.report["Differs"].append(
                            f"{rule['type']} {record['Name']}.{name} {record[name]!r}, "
                            f"and {source} states {value!r}"
                        )

    def do_writes(self) -> None:
        """Write each record the moved records make, or compare it with the one already there."""
        for type_name, values, source, defaults in self.writes:
            written = {k: v for k, v in values.items() if v not in EMPTY}
            self.map_values(type_name, written)
            self.coerce(type_name, written)
            key = str(written["Name"]).casefold()
            have = self.out[type_name].get(key)
            if have is None:
                self.out[type_name][key] = dict(written)
                self.origin[(type_name, key)] = f"written from {source}"
                self.report["Written"].append(f"{type_name} {written['Name']} from {source}")
                continue
            for name, value in written.items():
                if name == "Name" or name == "description" or name in defaults:
                    if have.get(name) in EMPTY and name != "Name":
                        have[name] = value
                    continue
                if have.get(name) in EMPTY:
                    have[name] = value
                elif isinstance(have[name], list):
                    have[name] += [v for v in values_of(value) if v not in have[name]]
                elif bare(have[name]) != bare(value):
                    self.report["Differs"].append(
                        f"{type_name} {written['Name']}: {name} {have[name]!r}, "
                        f"and {source} states {value!r}"
                    )

    def do_folds(self) -> None:
        """Make each folded record a value of the record it names."""
        for old_type, record, rule in self.folds:
            value = filled(rule["value"], record)
            ensure = rule.get("ensure")
            if ensure and value and str(value).casefold() not in self.out[ensure]:
                self.out[ensure][str(value).casefold()] = {"Name": value}
                self.report["Written"].append(f"{ensure} {value} from {old_type} {record['Name']}")
            target = self.out[rule["into"]].get(str(record.get(rule["by"]) or "").casefold())
            if target is None:
                self.report["Not placed"].append(
                    f"{old_type} {record['Name']}: {rule['by']} names no {rule['into']}"
                )
                continue
            name = rule["attribute"]
            if (self.attributes_of(rule["into"]).get(name) or {}).get("max") == -1:
                have = values_of(target.get(name))
                if value and value not in have:
                    target[name] = [*have, value]
            elif target.get(name) in EMPTY:
                target[name] = value
            elif str(target[name]) != str(value):
                self.report["Not placed"].append(
                    f"{old_type} {record['Name']}: {rule['into']} {target['Name']}.{name} "
                    f"already names {target[name]}"
                )
            if rule.get("describe"):
                self.describe(target, filled(rule["describe"], {**record, "none": ""}))
            self.report["Folded"].append(
                f"{old_type} {record['Name']} into {rule['into']} {target['Name']}"
            )

    def do_sames(self) -> None:
        """Describe each value that differs from what another record states."""
        for type_name, key, name, value, path in self.sames:
            record = self.out[type_name][key]
            hop, field_name = path.split(".")
            other = None
            if record.get(hop):
                targets = targets_of(self.attributes_of(type_name).get(hop) or {})
                other = next(
                    (
                        self.out[t][bare(record[hop])]
                        for t in targets
                        if bare(record[hop]) in self.out.get(t, {})
                    ),
                    None,
                )
            if other is not None and bare(other.get(field_name) or "") == bare(value):
                continue
            self.describe(record, f"{name[0].upper()}{name[1:]}: {value}.")

    def add_records(self) -> None:
        """Add the records the map states, where they are missing."""
        for type_name, records in self.map.get("records", {}).items():
            for record in records:
                self.out[type_name].setdefault(str(record["Name"]).casefold(), dict(record))

    def spell(self) -> None:
        """Spell each reference as its record does, with the type where a Name is shared."""
        names = {t: dict(held) for t, held in self.known.items()}
        for t, held in self.out.items():
            names.setdefault(t, {}).update({k: str(r["Name"]) for k, r in held.items()})
        for type_name, held in self.out.items():
            attributes = self.attributes_of(type_name)
            for key, record in held.items():
                for name, value in list(record.items()):
                    targets = targets_of(attributes.get(name) or {})
                    if not targets or value in EMPTY:
                        continue
                    spelled = list(
                        dict.fromkeys(
                            self.spelled(type_name, key, name, str(v), targets, names)
                            for v in values_of(value)
                        )
                    )
                    if isinstance(value, list):
                        record[name] = spelled
                    else:
                        record[name] = spelled[0] if len(spelled) == 1 else ";".join(spelled)

    def spelled(
        self,
        type_name: str,
        key: str,
        name: str,
        value: str,
        targets: list[str],
        names: dict[str, dict[str, str]],
    ) -> str:
        """Return one reference spelled as its record does, typed where its Name is shared."""
        typed, plain = typed_of(value, targets)
        holders = [t for t in targets if plain.casefold() in names.get(t, {})]
        label = f"{type_name} {self.out[type_name][key]['Name']}.{name}"
        if typed is None and len(holders) > 1:
            hint = self.hints.get((type_name, key, name))
            typed = hint if hint in holders else None
            if typed is None:
                self.report["Not placed"].append(
                    f"{label}: {plain} is a {' and a '.join(holders)}, "
                    "and the old record does not say which"
                )
                return value
        holder = typed if typed in holders else (holders[0] if holders else None)
        spelling = names.get(holder or "", {}).get(plain.casefold(), plain)
        if spelling != plain:
            self.report["Spelled"].append(f"{label}: {plain} as {spelling}")
        if len(holders) > 1:
            self.report["Typed"].append(f"{label}: {holder}: {spelling}")
            return f"{holder}: {spelling}"
        return spelling

    def result(self) -> Moved:
        """Return the new model with the carried types and attributes, the records and report."""
        structure = copy.deepcopy(self.new.structure)
        attributes = copy.deepcopy(self.new.attributes)
        parents = {e["name"] for e in structure}
        old_parents = {e["name"]: e.get("parent") for e in self.old.structure}
        for type_name, kept in self.carried_types.items():
            parent = old_parents.get(type_name)
            structure.append(
                {"name": type_name, "parent": parent if parent in parents else "Lookup Types"}
            )
            attributes[type_name] = kept
        carried = [
            *(d for t in self.carried_types for d in attributes[t].values()),
            *(d for held in self.carried_attributes.values() for d in held.values()),
        ]
        for definition in carried:
            targets = targets_of(definition)
            if targets:
                renamed = [self.rename.get(t, t) for t in targets]
                definition["referenceType"] = renamed[0] if len(renamed) == 1 else renamed
        for type_name, held in self.carried_attributes.items():
            attributes.setdefault(type_name, {}).update(held)
        for (old_type, new_type), count in sorted(self.moved.items()):
            if old_type not in self.carried_types:
                self.report["Moved"].append(f"{old_type} -> {new_type}: {count}")
        records = {t: list(held.values()) for t, held in self.out.items() if held}
        report = {s: counted(self.report[s]) for s in SECTIONS if self.report.get(s)}
        return Moved(structure, attributes, records, report)


def counted(lines: list[str]) -> list[str]:
    """Return lines in their first order, a line given more than once with its count."""
    counts = Counter(lines)
    return [f"{line} ({counts[line]} records)" if counts[line] > 1 else line for line in counts]


def move_all(
    old: Model,
    records: dict[str, list[Record]],
    new: Model,
    seeded: dict[str, list[Record]],
    the_map: Map,
    workspace: str,
    known: dict[str, list[Record]] | None = None,
) -> Moved:
    """Return the records of the old model moved into the new one by the map, with the report."""
    mover = Mover(old, new, seeded, the_map, workspace, known)
    for type_name in old.types():
        if records.get(type_name):
            mover.move_type(type_name, records[type_name])
    mover.do_fills()
    mover.do_writes()
    mover.do_folds()
    mover.add_records()
    mover.do_sames()
    mover.spell()
    return mover.result()


def write_folder(moved: Moved, new_folder: Path, out: Path) -> None:
    """Write the moved model and its data files to a new folder."""
    (out / "data").mkdir(parents=True)
    for name, value in (
        ("schema-structure.json", moved.structure),
        ("schema-attributes.json", moved.attributes),
    ):
        (out / name).write_text(
            json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n"
        )
    shutil.copy(new_folder / teams.FILE, out / teams.FILE)
    if (new_folder / MAP).is_file():
        shutil.copy(new_folder / MAP, out / MAP)
    for type_name, records in moved.records.items():
        files.write(out / "data", type_name, records)
