"""A release's software bill of materials: read, recorded, and compared."""

import hashlib
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol

from cmkit.errors import Failure
from cmkit.release import history
from cmkit.store import store

VERSIONS = {"SPDX-2.2": "2.2", "SPDX-2.3": "2.3"}
MANIFEST = "_manifest/spdx_2.2/manifest.spdx.json"
NONE = {"", "NOASSERTION", "NONE"}
SEVERITY = re.compile(r"^\[([^\]]+)\]\s*(.*)$")
AFFECTS = re.compile(r";\s*Affects .*$")


class Refused(Failure):
    """The file is no bill of materials the kit reads; the message names the form it found."""


@dataclass(frozen=True)
class Package:
    """One package of a bill of materials."""

    name: str
    version: str
    supplier: str
    license: str
    purl: str
    described: bool


@dataclass(frozen=True)
class Advisory:
    """One security advisory of a package."""

    package: str
    version: str
    identifier: str
    severity: str
    summary: str


@dataclass
class Bill:
    """What a bill of materials states."""

    sha256: str
    form: str
    version: str
    created: str
    creators: str
    packages: list[Package] = field(default_factory=list)
    files: list[tuple[str, str]] = field(default_factory=list)
    advisories: list[Advisory] = field(default_factory=list)


@dataclass
class Recorded:
    """A bill of materials as the store keeps it."""

    source: str
    recorded_at: str
    bill: Bill


class Reader(Protocol):
    """What reading a release build's file needs from the server."""

    def tag_builds(self, project: str, tag: str) -> list[dict[str, Any]]:
        """Return the builds whose source is the tag, newest first."""
        ...

    def build_artifacts(self, project: str, build: int) -> list[dict[str, Any]]:
        """Return a build's artifacts."""
        ...

    def container_items(self, container: int, path: str) -> list[dict[str, Any]]:
        """Return the items of an artifact's container under the path."""
        ...

    def container_file(self, container: int, path: str) -> bytes:
        """Return the bytes of one file of an artifact's container."""
        ...


def _refused(found: str) -> Refused:
    return Refused(f"The file is {found}; the kit reads SPDX 2.2 or 2.3 in JSON")


def _text(value: object) -> str:
    text = str(value or "").strip()
    return "" if text in NONE else text


def _supplier(value: object) -> str:
    text = _text(value)
    for start in ("Organization:", "Person:"):
        if text.startswith(start):
            return text[len(start) :].strip()
    return text


def _described(document: dict[str, Any]) -> set[str]:
    named = {str(n) for n in document.get("documentDescribes") or []}
    for link in document.get("relationships") or []:
        if link.get("relationshipType") == "DESCRIBES" and link.get("spdxElementId") == (
            document.get("SPDXID") or "SPDXRef-DOCUMENT"
        ):
            named.add(str(link.get("relatedSpdxElement")))
    return named


def _advisory(name: str, version: str, reference: dict[str, Any]) -> Advisory:
    identifier = str(reference.get("referenceLocator", "")).rstrip("/").rsplit("/", 1)[-1]
    comment = str(reference.get("comment") or "").strip()
    severity, summary = "unknown", comment
    bracketed = SEVERITY.match(comment)
    if bracketed:
        severity, summary = bracketed.group(1).strip(), bracketed.group(2)
    return Advisory(name, version, identifier, severity, AFFECTS.sub("", summary).strip())


def read(data: bytes) -> Bill:
    """Return what an SPDX 2.2 or 2.3 JSON file states; Refused naming another form."""
    try:
        document = json.loads(data)
    except (ValueError, UnicodeDecodeError) as error:
        raise _refused("not JSON") from error
    if not isinstance(document, dict):
        raise _refused("JSON with no spdxVersion")
    if "spdxVersion" not in document:
        if document.get("bomFormat") == "CycloneDX":
            raise _refused("a CycloneDX file")
        raise _refused("JSON with no spdxVersion")
    spelled = str(document["spdxVersion"])
    if spelled not in VERSIONS:
        raise _refused(spelled)
    created = document.get("creationInfo") or {}
    bill = Bill(
        sha256=hashlib.sha256(data).hexdigest(),
        form="SPDX",
        version=VERSIONS[spelled],
        created=str(created.get("created", "")),
        creators="; ".join(str(c) for c in created.get("creators") or []),
    )
    described = _described(document)
    seen: set[tuple[str, str]] = set()
    for package in document.get("packages") or []:
        name, version = _text(package.get("name")), _text(package.get("versionInfo"))
        references = package.get("externalRefs") or []
        purl = next(
            (
                str(r.get("referenceLocator", ""))
                for r in references
                if r.get("referenceCategory") == "PACKAGE-MANAGER"
                and r.get("referenceType") == "purl"
            ),
            "",
        )
        if (name, version) not in seen:
            seen.add((name, version))
            bill.packages.append(
                Package(
                    name=name,
                    version=version,
                    supplier=_supplier(package.get("supplier")),
                    license=_text(package.get("licenseConcluded"))
                    or _text(package.get("licenseDeclared")),
                    purl=purl,
                    described=str(package.get("SPDXID")) in described,
                )
            )
        bill.advisories += [
            _advisory(name, version, r)
            for r in references
            if r.get("referenceCategory") == "SECURITY"
            and str(r.get("referenceType", "")).lower() == "advisory"
        ]
    for item in document.get("files") or []:
        sha256 = next(
            (
                str(c.get("checksumValue", "")).lower()
                for c in item.get("checksums") or []
                if str(c.get("algorithm", "")).upper() == "SHA256"
            ),
            "",
        )
        bill.files.append((str(item.get("fileName", "")).removeprefix("./"), sha256))
    return bill


def record(folder: Path, tag: str, bill: Bill, source: str, at: str, dry_run: bool) -> None:
    """Record the tag's bill of materials in place of an earlier one.

    Outcomes: the four records replaced; nothing written on a dry run; history.NoTag for a tag
    the store lacks.
    """
    with store.connect(folder) as db:
        if not db.execute("SELECT 1 FROM tag WHERE name = ?", (tag,)).fetchone():
            raise history.NoTag(f"Tag {tag} is not in the store; run cm record load tags")
        if dry_run:
            return
        db.execute("BEGIN IMMEDIATE")
        for table in ("release_sbom", "release_package", "release_sbom_file", "release_advisory"):
            db.execute(f"DELETE FROM {table} WHERE tag = ?", (tag,))
        db.execute(
            "INSERT INTO release_sbom VALUES (?,?,?,?,?,?,?,?)",
            (tag, source, bill.sha256, bill.form, bill.version, bill.created, bill.creators, at),
        )
        db.executemany(
            "INSERT INTO release_package VALUES (?,?,?,?,?,?,?)",
            [
                (tag, p.name, p.version, p.supplier, p.license, p.purl, int(p.described))
                for p in bill.packages
            ],
        )
        db.executemany(
            "INSERT OR REPLACE INTO release_sbom_file VALUES (?,?,?)",
            [(tag, path, sha256) for path, sha256 in bill.files],
        )
        db.executemany(
            "INSERT OR REPLACE INTO release_advisory VALUES (?,?,?,?,?,?)",
            [
                (tag, a.package, a.version, a.identifier, a.severity, a.summary)
                for a in bill.advisories
            ],
        )
        db.commit()


def recorded(folder: Path, tag: str) -> Recorded | None:
    """Return the tag's recorded bill of materials, or None where none is recorded."""
    with store.connect(folder) as db:
        head = db.execute(
            "SELECT source, sha256, form, version, created, creators, recorded_at"
            " FROM release_sbom WHERE tag = ?",
            (tag,),
        ).fetchone()
        if head is None:
            return None
        source, sha256, form, version, created, creators, at = (str(v or "") for v in head)
        bill = Bill(sha256, form, version, created, creators)
        bill.packages = [
            Package(str(n), str(v or ""), str(s or ""), str(lic or ""), str(u or ""), bool(d))
            for n, v, s, lic, u, d in db.execute(
                "SELECT name, version, supplier, license, purl, described FROM release_package"
                " WHERE tag = ? ORDER BY name COLLATE NOCASE, version",
                (tag,),
            )
        ]
        bill.files = [
            (str(p), str(h or ""))
            for p, h in db.execute(
                "SELECT path, sha256 FROM release_sbom_file WHERE tag = ? ORDER BY path", (tag,)
            )
        ]
        bill.advisories = [
            Advisory(*(str(v or "") for v in row))
            for row in db.execute(
                "SELECT package, version, identifier, severity, summary FROM release_advisory"
                " WHERE tag = ? ORDER BY package COLLATE NOCASE, identifier",
                (tag,),
            )
        ]
    return Recorded(source, at, bill)


def _kept(reader: Reader, project: str, build: int) -> tuple[str, int, str] | None:
    """Return the artifact, container, and path of the build's file, or None where it has none."""
    for artifact in reader.build_artifacts(project, build):
        resource = artifact.get("resource") or {}
        parts = str(resource.get("data", "")).split("/", 2)
        if resource.get("type") != "Container" or len(parts) < 3 or not parts[1].isdigit():
            continue
        name, container = str(artifact.get("name", "")), int(parts[1])
        for item in reader.container_items(container, name):
            path = str(item.get("path", ""))
            if item.get("itemType") == "file" and f"/{path}".endswith(f"/{MANIFEST}"):
                return name, container, path
    return None


def from_build(reader: Reader, project: str, tag: str) -> tuple[bytes, str]:
    """Return the file the newest completed build of the tag kept, and where it came from.

    Outcomes: the file and the build, artifact, and path; Refused where the tag has no build in
    the project, or where no completed build kept the file, naming the builds read.
    """
    builds = reader.tag_builds(project, tag)
    if not builds:
        raise Refused(f"No build of {tag} in {project}")
    read = []
    for build in builds:
        if build.get("status") != "completed":
            continue
        named = f"build {build.get('buildNumber', '')} ({build['id']})"
        read.append(named)
        found = _kept(reader, project, int(build["id"]))
        if found:
            name, container, path = found
            source = f"{named}, artifact {name}, {path.removeprefix(name + '/')}"
            return reader.container_file(container, path), source
    listed = ", ".join(read) or "none completed"
    raise Refused(f"No completed build of {tag} kept {MANIFEST}; read {listed}")


COMMERCIAL = {"cots", "gots"}


def _versions(packages: list[Package]) -> dict[str, tuple[str, list[str]]]:
    """Return each package the document does not describe, by folded name, with its versions."""
    found: dict[str, tuple[str, list[str]]] = {}
    for p in packages:
        if not p.described:
            name, versions = found.setdefault(p.name.casefold(), (p.name, []))
            versions.append(p.version)
    return found


def compare(earlier: list[Package], later: list[Package]) -> list[dict[str, str]]:
    """Return the packages added, removed, and changed in version since the earlier release.

    Outcomes per row: added, removed, or changed, by name with A to Z folded, in name order;
    the package the document describes is the release and has no row.
    """
    before, after = _versions(earlier), _versions(later)
    rows = []
    for key in sorted(before.keys() | after.keys()):
        name = (after.get(key) or before[key])[0]
        now = ", ".join(sorted(after[key][1])) if key in after else ""
        then = ", ".join(sorted(before[key][1])) if key in before else ""
        if key not in before:
            change = "added"
        elif key not in after:
            change = "removed"
        else:
            change = "changed" if now != then else ""
        if change:
            rows.append(
                {"Package": name, "Change": change, "Version": now, "Earlier version": then}
            )
    return rows


def check(packages: list[Package], values: list[tuple[str, str, str, str]]) -> list[dict[str, str]]:
    """Return the differences between the packages and the CMDB's component and supplied rows.

    Outcomes per row, in name order: not in the CMDB, for a package no row names; not in the bill
    of materials, for a COTS or GOTS product no package names; version differs, for a supplied
    product whose version is not its package's.
    """
    listed = _versions(packages)
    known = {name.casefold() for part, name, _, _ in values if part in ("component", "supplied")}
    rows = [
        {
            "Name": name,
            "Finding": "not in the CMDB",
            "Bill of materials": ", ".join(found),
            "CMDB": "",
        }
        for key, (name, found) in listed.items()
        if key not in known
    ]
    for part, name, version, origin in values:
        if part != "supplied":
            continue
        cmdb = ", ".join(v for v in (version, origin) if v)
        found = listed.get(name.casefold())
        if found is None:
            if origin.casefold() in COMMERCIAL:
                rows.append(
                    {
                        "Name": name,
                        "Finding": "not in the bill of materials",
                        "Bill of materials": "",
                        "CMDB": cmdb,
                    }
                )
        elif version and version not in found[1]:
            rows.append(
                {
                    "Name": name,
                    "Finding": "version differs",
                    "Bill of materials": ", ".join(found[1]),
                    "CMDB": cmdb,
                }
            )
    return sorted(rows, key=lambda r: r["Name"].casefold())


def against_media(
    files: list[tuple[str, str]], media: list[tuple[str, str]]
) -> list[dict[str, str]]:
    """Return the files the bill of materials and the media record do not share alike.

    Outcomes per row, in path order: only in the bill of materials, only in the media, or hash
    differs, with both hashes.
    """
    listed, recorded = dict(files), dict(media)
    rows = []
    for path in sorted(listed.keys() | recorded.keys()):
        listed_hash, recorded_hash = listed.get(path, ""), recorded.get(path, "")
        if path not in recorded:
            finding = "only in the bill of materials"
        elif path not in listed:
            finding = "only in the media"
        elif listed_hash.lower() != recorded_hash.lower():
            finding = "hash differs"
        else:
            continue
        rows.append(
            {
                "File": path,
                "Finding": finding,
                "Bill of materials": listed_hash,
                "Media": recorded_hash,
            }
        )
    return rows


def values_of(folder: Path, tag: str) -> list[tuple[str, str, str, str]]:
    """Return the tag's component and supplied rows of the release values."""
    with store.connect(folder) as db:
        return [
            (str(p), str(n), str(v or ""), str(d or ""))
            for p, n, v, d in db.execute(
                "SELECT part, name, value, detail FROM release_value WHERE tag = ?"
                " AND part IN ('component', 'supplied') ORDER BY part, name",
                (tag,),
            )
        ]


def media_of(folder: Path, tag: str) -> list[tuple[str, str]]:
    """Return the tag's recorded media files with their hashes."""
    with store.connect(folder) as db:
        return [
            (str(p), str(h))
            for p, h in db.execute(
                "SELECT path, sha256 FROM release_media WHERE tag = ? ORDER BY path", (tag,)
            )
        ]
