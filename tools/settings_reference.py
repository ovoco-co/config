"""Write the settings reference page and the editor's JSON Schemas from the table of lines.

Run from the repository's top after a change to `cmkit/settings/lines.py`:
    python tools/settings_reference.py docs/manual/reference
With --check it writes nothing and fails where a file differs from what the table makes, so
the gate catches a table changed without its page and schemas.
"""

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from cmkit.settings import lines

SCHEMAS = {
    lines.APP: "settings.schema.json",
    lines.REPOSITORY: "repository.schema.json",
    lines.LOCAL: "local.schema.json",
}
PAGE = "settings.md"
HEADER = """# Settings reference

This page is written from the table of settings lines, `cmkit/settings/lines.py`, by
`tools/settings_reference.py`; don't edit it by hand. Regenerate it after a change to the
table, as the gate checks.

A name with `<placeholder>` stands for one table for each of its kind, such as one for each
repository. A line marked "per project" may be set for one project in a `[projects.<project>]`
table of the app's file. The JSON Schemas beside this page, in `schemas/`, give the same lines
to an editor that reads them, such as VS Code with Even Better TOML.
"""


def _value(kind: str | tuple[str, ...]) -> dict[str, Any]:
    """Return the JSON Schema of one line's value."""
    if isinstance(kind, tuple):
        return {"type": "string", "enum": list(kind)}
    text: dict[str, Any] = {"type": "string"}
    kinds: dict[str, dict[str, Any]] = {
        lines.TEXT: text,
        lines.PATH: text,
        lines.URL: text,
        lines.PATTERN: text,
        lines.INT: {"type": "integer"},
        lines.BOOL: {"type": "boolean"},
        lines.TEXTS: {"type": "array", "items": text},
        lines.PAIRS: {"type": "object", "additionalProperties": text},
        lines.LISTS: {"type": "object", "additionalProperties": {"type": "array", "items": text}},
        lines.TABLES: {"type": "array", "items": {"type": "object"}},
        lines.FREE: {"type": "object"},
    }
    return kinds[kind]


def _described(line: lines.Line) -> dict[str, Any]:
    found = dict(_value(line.type))
    found["description"] = line.doc
    if line.default is not None:
        found["default"] = line.default
    return found


def schema(file: str) -> dict[str, Any]:
    """Return the JSON Schema (Draft 4, as Taplo reads) of one kind of settings file."""
    sections: dict[str, dict[str, Any]] = {}
    for line in lines.LINES:
        if file not in line.files:
            continue
        parts = line.name.split(".")
        section = sections.setdefault(
            parts[0], {"type": "object", "properties": {}, "additionalProperties": False}
        )
        if len(parts) == 2 and parts[1].startswith("<"):
            section.pop("properties", None)
            section["additionalProperties"] = _described(line)
        elif len(parts) == 2:
            section["properties"][parts[1]] = _described(line)
        else:
            # a table of tables: the tables' lines, in place of any one-line form of its name
            held = section["properties"].get(parts[1], {})
            if "properties" not in held.get("additionalProperties", {}):
                held = {
                    "type": "object",
                    "additionalProperties": {"type": "object", "properties": {}},
                    **({"description": held["description"]} if "description" in held else {}),
                }
                section["properties"][parts[1]] = held
            held["additionalProperties"]["properties"][parts[2]] = _described(line)
    return {
        "$schema": "http://json-schema.org/draft-04/schema#",
        "title": f"cm-kit {file}",
        "type": "object",
        "properties": {"format": {"type": "integer"}, **sections},
        "additionalProperties": False,
    }


def _shown(value: object) -> str:
    if value is None:
        return ""
    return f"`{json.dumps(value)}`"


def page() -> str:
    """Return the reference page: a table of each file's lines."""
    parts = [HEADER]
    for file in SCHEMAS:
        parts.append(f"## {file}\n")
        parts.append("| Line | Type | Default | Per project | Meaning |")
        parts.append("| --- | --- | --- | --- | --- |")
        for line in lines.LINES:
            if file not in line.files:
                continue
            kind = " or ".join(line.type) if isinstance(line.type, tuple) else line.type
            meaning = line.doc + (f"; checked: {line.check}" if line.check else "")
            project = "yes" if line.project and file == lines.APP else ""
            parts.append(
                f"| `{line.name}` | {kind} | {_shown(line.default)} | {project} | {meaning} |"
            )
        parts.append("")
    return "\n".join(parts)


def made() -> dict[str, str]:
    """Return each file this tool writes, by its path under the reference folder."""
    found = {PAGE: page()}
    for file, name in SCHEMAS.items():
        found[f"schemas/{name}"] = json.dumps(schema(file), indent=2) + "\n"
    return found


def main() -> int:
    """Write or check the page and the schemas."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("folder", help="the reference folder, docs/manual/reference")
    parser.add_argument("--check", action="store_true", help="fail where a file differs")
    args = parser.parse_args()
    folder = Path(args.folder)
    differing = []
    for name, text in made().items():
        path = folder / name
        if args.check:
            if not path.is_file() or path.read_text(encoding="utf-8") != text:
                differing.append(name)
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")
        print(f"Wrote {path}")
    if differing:
        print(
            f"{', '.join(differing)} differ from the settings table;"
            " run tools/settings_reference.py docs/manual/reference",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
