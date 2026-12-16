"""Structured exports read as tables: a bill of materials, or a tool's list of records."""

import json
from typing import Any

SPDX_HEADS = (
    "SPDXID",
    "Name",
    "Version",
    "Supplier",
    "Originator",
    "License",
    "Checksum",
    "PURL",
    "Download",
    "Description",
)
CYCLONEDX_HEADS = (
    "bom-ref",
    "Name",
    "Version",
    "Group",
    "Type",
    "Supplier",
    "License",
    "Hash",
    "PURL",
    "Description",
)
PARTY_MARKS = ("Organization:", "Person:", "Tool:")
NOT_GIVEN = ("NOASSERTION", "NONE")


class NotATable(ValueError):
    """A JSON file of no layout the kit reads as a table."""


def party(value: Any) -> str:
    """Return a supplier or originator without the SPDX mark before it."""
    text = str(value or "").strip()
    for mark in PARTY_MARKS:
        if text.startswith(mark):
            return text[len(mark) :].strip()
    return "" if text in NOT_GIVEN else text


def digest(algorithm: Any, value: Any) -> str:
    """Return a checksum as its algorithm in lower case, a colon, and its value."""
    return f"{str(algorithm).lower().replace('-', '')}:{value}" if algorithm and value else ""


def given(value: Any) -> str:
    """Return a field's text, or nothing where SPDX says it gives none."""
    text = "" if value is None else str(value).strip()
    return "" if text in NOT_GIVEN else text


def purl_of(package: dict[str, Any]) -> str:
    """Return a package's package URL from its external references."""
    for ref in package.get("externalRefs") or []:
        if isinstance(ref, dict) and str(ref.get("referenceType", "")).lower() == "purl":
            return str(ref.get("referenceLocator", ""))
    return ""


def spdx_rows(document: dict[str, Any]) -> list[list[object]]:
    """Return an SPDX document's packages as rows, the headings first."""
    rows: list[list[object]] = [list(SPDX_HEADS)]
    for package in document.get("packages") or []:
        if not isinstance(package, dict):
            continue
        sums = [s for s in package.get("checksums") or [] if isinstance(s, dict)]
        rows.append(
            [
                given(package.get("SPDXID")),
                given(package.get("name")),
                given(package.get("versionInfo")),
                party(package.get("supplier")),
                party(package.get("originator")),
                given(package.get("licenseConcluded") or package.get("licenseDeclared")),
                digest(sums[0].get("algorithm"), sums[0].get("checksumValue")) if sums else "",
                purl_of(package),
                given(package.get("downloadLocation")),
                given(package.get("summary") or package.get("description")),
            ]
        )
    return rows


def license_of(component: dict[str, Any]) -> str:
    """Return a CycloneDX component's licenses, joined."""
    found = []
    for item in component.get("licenses") or []:
        if not isinstance(item, dict):
            continue
        if item.get("expression"):
            found.append(str(item["expression"]))
        licence = item.get("license") if isinstance(item.get("license"), dict) else {}
        if licence:
            found.append(str(licence.get("id") or licence.get("name") or ""))
    return "; ".join(f for f in found if f)


def cyclonedx_rows(document: dict[str, Any]) -> list[list[object]]:
    """Return a CycloneDX document's components as rows, the headings first."""
    rows: list[list[object]] = [list(CYCLONEDX_HEADS)]
    for component in document.get("components") or []:
        if not isinstance(component, dict):
            continue
        hashes = [h for h in component.get("hashes") or [] if isinstance(h, dict)]
        supplier = component.get("supplier")
        rows.append(
            [
                given(component.get("bom-ref")),
                given(component.get("name")),
                given(component.get("version")),
                given(component.get("group")),
                given(component.get("type")),
                given(
                    supplier.get("name")
                    if isinstance(supplier, dict)
                    else component.get("publisher")
                ),
                license_of(component),
                digest(hashes[0].get("alg"), hashes[0].get("content")) if hashes else "",
                given(component.get("purl")),
                given(component.get("description")),
            ]
        )
    return rows


def records_of(found: Any) -> list[dict[str, Any]] | None:
    """Return a list of objects, or an object's one list of objects, or none."""
    if isinstance(found, list) and found and all(isinstance(o, dict) for o in found):
        return found
    if isinstance(found, dict):
        lists = [
            v
            for v in found.values()
            if isinstance(v, list) and v and all(isinstance(o, dict) for o in v)
        ]
        if len(lists) == 1:
            return lists[0]
    return None


def cell(value: Any) -> object:
    """Return a value as a cell, a nested one written as JSON on one line."""
    if isinstance(value, dict | list):
        return json.dumps(value, ensure_ascii=False)
    return value


def list_rows(records: list[dict[str, Any]]) -> list[list[object]]:
    """Return a list of objects as rows: a column for each key, in the order first met."""
    heads = list(dict.fromkeys(k for r in records for k in r))
    return [list(heads), *([cell(r.get(h)) for h in heads] for r in records)]


def table_of(text: str) -> tuple[str, list[list[object]]]:
    """Return what a JSON file is, and its rows, refusing a file of no layout the kit reads."""
    try:
        found = json.loads(text)
    except ValueError as error:
        raise NotATable(f"not JSON ({error})") from error
    if isinstance(found, dict) and found.get("spdxVersion") and "packages" in found:
        title = f"{found.get('spdxVersion')} packages of {found.get('name', 'the document')}"
        return title, spdx_rows(found)
    if isinstance(found, dict) and found.get("bomFormat") == "CycloneDX":
        title = f"CycloneDX {found.get('specVersion', '')} components".replace("  ", " ")
        return title, cyclonedx_rows(found)
    records = records_of(found)
    if records is None:
        raise NotATable("a JSON file that is not a list of records or a bill of materials")
    return f"{len(records)} records", list_rows(records)
