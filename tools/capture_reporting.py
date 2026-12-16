"""Capture a server's answers to the reporting APIs that Phase 8.3 would read, with nothing private.

    python tools/capture_reporting.py <collection> <project> capture.json
    python tools/capture_reporting.py <collection> <project> capture.json --auth entra

Phase 8.3, the work-item loader on the reporting revisions API, waits on the shapes the
team's Azure DevOps Server really gives: its identity references, its link records, its
paging. This asks the server for the first page of each of the two reporting lists the loader
would read, as the loader would ask, and writes what came back, with the private parts
replaced, so the file can be the tests' fixture:

- every person becomes `Person 1`, `Person 2`... (the same person, the same number), their
  ids and addresses placeholders;
- the server's address becomes `https://ado.example/collection`, and the project's name
  `Project`;
- a field's text (a title, an area or iteration path, anything not on the kept list) becomes
  its length, or a path its depth; ids, revisions, states, types, reasons and dates are kept,
  since the loader reads them.

The token comes as the kit signs in: by `--auth` (`pat`, the default, reads the variable
`--token-variable` names, `CM_TOKEN` by default). Nothing is sent anywhere but the server.
"""

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any
from urllib.parse import quote, urlencode

from cmkit import ado, signin

SERVER = "https://ado.example/collection"
PROJECT = "Project"
# The fields the loader reads whose values are kept as the server gave them.
KEPT = frozenset(
    {
        "System.Id",
        "System.Rev",
        "System.WorkItemType",
        "System.State",
        "System.Reason",
        "System.Parent",
        "System.CreatedDate",
        "System.ChangedDate",
        "System.IsDeleted",
    }
)
# The fields asked for: the loader's, and the reason a state moved.
FIELDS = sorted(KEPT | {"System.Title", "System.IterationPath", "System.AreaPath"})
IDENTITY_KEYS = frozenset({"uniqueName", "displayName"})
GUID = re.compile(r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}")


class Redactor:
    """Replace what's private in a server's answer, the same value the same way throughout."""

    def __init__(self, collection: str, project: str) -> None:
        """Keep the server's address and the project's name, to replace where they appear."""
        self._collection = ado.address(collection)
        self._project = project
        self._people: dict[str, int] = {}
        self._guids: dict[str, str] = {}

    def _person(self, key: str) -> int:
        return self._people.setdefault(key.lower(), len(self._people) + 1)

    def _guid(self, found: re.Match[str]) -> str:
        value = found.group(0).lower()
        return self._guids.setdefault(value, f"00000000-0000-0000-0000-{len(self._guids) + 1:012d}")

    def text(self, value: str) -> str:
        """Return a string with the server's address, the project and every GUID replaced."""
        value = value.replace(self._collection, SERVER)
        value = re.sub(re.escape(self._project), PROJECT, value, flags=re.IGNORECASE)
        return GUID.sub(self._guid, value)

    def identity(self, ref: dict[str, Any]) -> dict[str, Any]:
        """Return an identity reference as `Person n`, its keys kept and its values replaced."""
        n = self._person(str(ref.get("uniqueName") or ref.get("displayName") or ""))
        out: dict[str, Any] = {}
        for key, value in ref.items():
            if key == "displayName":
                out[key] = f"Person {n}"
            elif key == "uniqueName":
                out[key] = f"person-{n}"
            elif isinstance(value, str) and GUID.fullmatch(value):
                out[key] = self.text(value)
            elif isinstance(value, str):
                out[key] = f"<{key} of person {n}>"
            else:
                out[key] = self.value(value)
        return out

    def field(self, name: str, value: Any) -> Any:
        """Return a field's value: kept where the loader reads it, its shape where it's text."""
        if isinstance(value, dict) and IDENTITY_KEYS & value.keys():
            return self.identity(value)
        if name in KEPT or not isinstance(value, str):
            return self.value(value)
        if value.endswith(">") and "<" in value:
            return f"<person as text, {len(value)} chars>"
        if "\\" in value:
            return f"<path, {value.count(chr(92)) + 1} levels>"
        return f"<text, {len(value)} chars>"

    def value(self, value: Any) -> Any:
        """Return any part of an answer with every private part replaced."""
        if isinstance(value, dict):
            if IDENTITY_KEYS & value.keys():
                return self.identity(value)
            out: dict[str, Any] = {}
            for key, part in value.items():
                if key == "fields" and isinstance(part, dict):
                    out[key] = {name: self.field(name, v) for name, v in part.items()}
                else:
                    out[key] = self.value(part)
            return out
        if isinstance(value, list):
            return [self.value(part) for part in value]
        if isinstance(value, str):
            return self.text(value)
        return value


def asked(collection: str, project: str, size: int) -> dict[str, str]:
    """Return the two reporting lists' addresses, asked as the loader would ask them."""
    base = f"{ado.address(collection)}/{ado.part(project)}/_apis/wit/reporting"
    revisions = urlencode(
        {
            "fields": ",".join(FIELDS),
            "includeIdentityRef": "true",
            "includeDeleted": "true",
            "$maxPageSize": str(size),
            "api-version": "7.0",
        },
        quote_via=quote,
    )
    links = urlencode({"api-version": "7.0"}, quote_via=quote)
    return {
        "workitemrevisions": f"{base}/workitemrevisions?{revisions}",
        "workitemlinks": f"{base}/workitemlinks?{links}",
    }


def capture(client: ado.Client, addresses: dict[str, str], redactor: Redactor) -> dict[str, Any]:
    """Return each list's first page, redacted, with its continuation header, as one record.

    Outcomes: each list's page as the server gave it, redacted; where the server refuses one
    (an older server without it), its refusal in its place, so the capture still says so.
    """
    pages: dict[str, Any] = {}
    for name, url in addresses.items():
        try:
            answer, more = client.first_page(url)
        except ado.ServerError as refused:
            pages[name] = {"refused": redactor.text(str(refused))}
            continue
        pages[name] = {"asked": redactor.text(url), "more": more, "answer": redactor.value(answer)}
    return pages


def main(argv: list[str]) -> int:
    """Capture the first page of each reporting list into the file named; say what it holds."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument("collection", help="the collection's address")
    parser.add_argument("project", help="a project in it with work items")
    parser.add_argument("output", type=Path, help="the file to write the capture to")
    parser.add_argument("--auth", choices=signin.AUTHS, default=signin.PAT)
    parser.add_argument("--token-variable", default="CM_TOKEN")
    parser.add_argument("--size", type=int, default=50, help="the most records on each page")
    args = parser.parse_args(argv)
    token = signin.token(args.auth, args.token_variable)
    if not token:
        print(signin.missing(args.auth, args.token_variable), file=sys.stderr)
        return 1
    client = ado.Client(args.collection, token, bearer=signin.bearer(args.auth))
    redactor = Redactor(args.collection, args.project)
    try:
        pages = capture(client, asked(args.collection, args.project, args.size), redactor)
    except (ado.CredentialRefused, ado.Unreachable) as failed:
        print(failed, file=sys.stderr)
        return 1
    args.output.write_text(json.dumps(pages, indent=2) + "\n", encoding="utf-8")
    for name, page in pages.items():
        if "refused" in page:
            print(f"{name}: refused: {page['refused']}")
        else:
            print(f"{name}: {len(page['answer'].get('values', []))} records")
    print(f"Wrote {args.output}; read it before you send it on.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
