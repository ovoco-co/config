"""A release's software bill of materials: read, recorded, and compared."""

import hashlib
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol

from cmkit.database import records
from cmkit.errors import Failure
from cmkit.release import history, values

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
    if not history.tag_row(tag, "name"):
        raise history.NoTag(f"Tag {tag} is not in the store; run cm record load tags")
    if dry_run:
        return
    session = records.current()
    facts = session.facts
    facts.replace(
        "release_sbom",
        [
            {
                "tag": tag,
                "source": source,
                "sha256": bill.sha256,
                "form": bill.form,
                "version": bill.version,
                "created": bill.created,
                "creators": bill.creators,
                "recorded_at": at,
            }
        ],
        {"tag": tag},
    )
    facts.replace(
        "release_package",
        [
            {
                "tag": tag,
                "name": p.name,
                "version": p.version,
                "supplier": p.supplier,
                "license": p.license,
                "purl": p.purl,
                "described": int(p.described),
            }
            for p in bill.packages
        ],
        {"tag": tag},
    )
    # a file or advisory the bill names twice is kept as it is named last
    files = {path.casefold(): (path, sha256) for path, sha256 in bill.files}
    facts.replace(
        "release_sbom_file",
        [{"tag": tag, "path": path, "sha256": sha256} for path, sha256 in files.values()],
        {"tag": tag},
    )
    advisories = {
        (a.package.casefold(), a.version.casefold(), a.identifier.casefold()): a
        for a in bill.advisories
    }
    facts.replace(
        "release_advisory",
        [
            {
                "tag": tag,
                "package": a.package,
                "version": a.version,
                "identifier": a.identifier,
                "severity": a.severity,
                "summary": a.summary,
            }
            for a in advisories.values()
        ],
        {"tag": tag},
    )
    session.commit()


def recorded(folder: Path, tag: str) -> Recorded | None:
    """Return the tag's recorded bill of materials, or None where none is recorded."""
    facts = records.current().facts
    heads = facts.rows("release_sbom", {"tag": tag})
    if not heads:
        return None
    head = heads[0]
    source, sha256, form, version, created, creators, at = (
        str(head[n] or "")
        for n in ("source", "sha256", "form", "version", "created", "creators", "recorded_at")
    )
    bill = Bill(sha256, form, version, created, creators)
    packages = sorted(
        facts.rows("release_package", {"tag": tag}),
        key=lambda r: (str(r["name"]).casefold(), str(r["version"] or "")),
    )
    bill.packages = [
        Package(
            str(r["name"]),
            str(r["version"] or ""),
            str(r["supplier"] or ""),
            str(r["license"] or ""),
            str(r["purl"] or ""),
            bool(r["described"]),
        )
        for r in packages
    ]
    bill.files = [
        (str(r["path"]), str(r["sha256"] or ""))
        for r in sorted(facts.rows("release_sbom_file", {"tag": tag}), key=lambda r: str(r["path"]))
    ]
    advisories = sorted(
        facts.rows("release_advisory", {"tag": tag}),
        key=lambda r: (str(r["package"]).casefold(), str(r["identifier"])),
    )
    bill.advisories = [
        Advisory(
            *(str(r[n] or "") for n in ("package", "version", "identifier", "severity", "summary"))
        )
        for r in advisories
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


def values_of(tag: str) -> list[tuple[str, str, str, str]]:
    """Return the tag's component and supplied rows of the release values."""
    return [
        (part, name, value, detail)
        for part, name, value, detail, _ in values.of_release(tag)
        if part in ("component", "supplied")
    ]


def media_of(folder: Path, tag: str) -> list[tuple[str, str]]:
    """Return the tag's recorded media files with their hashes."""
    found = records.current().facts.rows("release_media", {"tag": tag})
    return [(str(r["path"]), str(r["sha256"])) for r in sorted(found, key=lambda r: str(r["path"]))]
