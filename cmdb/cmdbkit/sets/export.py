"""Rows back into records, and the working set's files."""

from datetime import date
from pathlib import Path
from typing import Any

from cmdbkit.model import Model
from cmdbkit.names import name_of
from cmdbkit.records import files
from cmdbkit.records.files import Record
from cmdbkit.records.rows import Rows
from cmdbkit.tables.plan import column_of, either_of, kind_of, targets_of


def value_of(value: Any) -> Any:
    """Return a column's value as a data file states it."""
    return value.isoformat() if isinstance(value, date) else value


def named(targets: list[str], table: str, name: str, held: Rows) -> str:
    """Return a Name as a data file states it, with its type first where another listed type
    has a record of the same Name."""
    sharing = [t for t in targets if name in held.rows.get(name_of(t), {})]
    if len(sharing) < 2:
        return name
    return f"{next(t for t in targets if name_of(t) == table)}: {name}"


def records_of(model: Model, held: Rows) -> dict[str, list[Record]]:
    """Return each type's records as the data files state them, an empty value left out."""
    found: dict[str, list[Record]] = {}
    for type_name in model.types():
        table = name_of(type_name)
        records = []
        for name, row in held.rows.get(table, {}).items():
            record: Record = {"Name": name}
            for attribute, definition in model.attributes[type_name].items():
                targets = targets_of(definition)
                if kind_of(definition) == "references":
                    link = f"{table}__{name_of(attribute)}"
                    value: Any = [
                        named(targets, holder, target, held)
                        for holder, target in held.links.get(link, {}).get(name, [])
                    ]
                elif either := either_of(attribute, definition):
                    value = next(
                        (
                            named(targets, name_of(t), row[c], held)
                            for c, t in either.items()
                            if row.get(c) is not None
                        ),
                        None,
                    )
                else:
                    value = value_of(row.get(column_of(attribute, definition)))
                if value is not None and value != []:
                    record[attribute] = value
            records.append(record)
        found[type_name] = records
    return found


def refusal(folder: Path, model_folder: Path) -> str | None:
    """Return why a folder cannot take a working set, or None."""
    if folder.resolve().is_relative_to(model_folder.resolve()):
        return (
            f"{folder} is inside the model folder {model_folder}; a working set belongs outside it"
        )
    if folder.is_dir() and any(folder.iterdir()):
        return f"{folder} has files; export into a new or empty folder"
    return None


def write(folder: Path, records: dict[str, list[Record]]) -> None:
    """Write one data file per type with records."""
    folder.mkdir(parents=True, exist_ok=True)
    for type_name, listed in records.items():
        if listed:
            files.write(folder, type_name, listed)
