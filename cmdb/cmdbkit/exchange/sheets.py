"""A function per cm-kit sheet, and the CSV writer."""

import csv
import io
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from typing import Any

from cmdbkit.records.files import Record

Records = dict[str, list[Record]]
SHOULD_RUN = ("shipped", "installed")
APPROVED = ("released", "superseded", "archived")
NAMED = (
    "Actual Location",
    "Actual Organization",
    "Actual Person",
    "Actual Post",
    "Actual Resource",
    "Capability",
    "Fielded Capability",
    "Information",
    "Service",
    "Software",
    "System",
    "Version",
)
LIST = ";"


@dataclass(frozen=True)
class Sheet:
    """A cm-kit sheet: its file, its header, its rows sorted, and the records left out with why."""

    file: str
    header: tuple[str, ...]
    rows: list[tuple[str, ...]]
    left_out: list[tuple[str, str, str]]


def cell(value: Any) -> str:
    """Return a record's value as a cell: a list joined by semicolons, empty for none."""
    if value is None:
        return ""
    if isinstance(value, list):
        return LIST.join(str(v) for v in value)
    return str(value)


def sheet(
    file: str,
    header: tuple[str, ...],
    rows: Sequence[tuple[str, ...]],
    left_out: list[tuple[str, str, str]],
) -> Sheet:
    """Return a sheet with its rows and its left out records sorted."""
    return Sheet(file, header, sorted(rows), sorted(left_out))


def bare(records: Records, value: Any) -> str:
    """Return a reference's Name without the type it names first, empty for none."""
    text = cell(value)
    head, _, tail = text.partition(": ")
    return tail if tail and (head in records or head in NAMED) else text


def installs(records: Records, today: str | None = None) -> Sheet:
    """Return what each fielded system in place on the day should run.

    A configuration counts where it is shipped or installed, the day is within its dates, and no
    configuration that counts replaced it. A system takes the configurations at its location for
    its platform role, or those with no role where its role has none; a system with no role takes
    them all. One version among them is its row. A system not in place on the day has no row.
    """
    day = today or date.today().isoformat()
    should = [
        c
        for c in records.get("Capability Configuration", [])
        if kind(records, c.get("deploymentStatus")) in SHOULD_RUN
        and c.get("location")
        and c.get("version")
        and current(c, day)
    ]
    names = {fold(str(c["Name"])) for c in should}
    by_site: dict[str, list[Record]] = {}
    for configuration in should:
        if fold(bare(records, configuration.get("replacedBy"))) not in names:
            place = fold(bare(records, configuration["location"]))
            by_site.setdefault(place, []).append(configuration)
    rows, left_out = [], []
    for system in records.get("Fielded Capability", []):
        if not current(system, day):
            continue
        name, site = str(system["Name"]), bare(records, system.get("location"))
        at_site = by_site.get(fold(site), [])
        role = bare(records, system.get("platformRole"))
        taken = at_site
        if role:
            own = [c for c in at_site if kind(records, c.get("platformRole")) == fold(role)]
            taken = own or [c for c in at_site if not c.get("platformRole")]
        found = sorted({bare(records, c["version"]) for c in taken})
        if len(found) == 1:
            rows.append((site, name, found[0], ""))
            continue
        why = "its location has no capability configuration shipped or installed"
        if found:
            why = f"its location's configurations name more than one version: {', '.join(found)}"
        elif at_site:
            why += f" for its platform role {role}"
        left_out.append(("Fielded Capability", name, why))
    return sheet("install-expected.csv", ("Site", "System", "Release", "Updates"), rows, left_out)


HOSTED = ("hostedsoftware", "platform")


def current(record: Record, today: str) -> bool:
    """Return whether a dated record is in effect on the day: begun, and its last day not past."""
    begun = str(record.get("startDate") or "") <= today
    return begun and (not record.get("endDate") or str(record["endDate"]) >= today)


def fold(value: str) -> str:
    """Return a Name as references match it, with case folded."""
    return value.casefold()


def kind(records: Records, value: Any) -> str:
    """Return a list value as the record check matches it: bare, with case folded."""
    return fold(bare(records, value))


def unique(values: list[str]) -> list[str]:
    """Return the values that are not empty, each once, in the order first given."""
    return list(dict.fromkeys(v for v in values if v))


def services(records: Records, today: str | None = None) -> Sheet:
    """Return the shared services, a row per service someone owns on the day.

    The owner is whoever a current ResponsibleOwner responsibility for the service names: a person,
    a post, or an organization. The host, the version, and the support end come from the resources
    that provide the service now. The services it depends on are those its `dependsOn` names, and
    those that provide a resource its own resources depend on.
    """
    day = today or date.today().isoformat()
    owners: dict[str, str] = {}
    for duty in records.get("Actual Responsibility", []):
        owns = kind(records, duty.get("responsibleRoleKind")) == "responsibleowner"
        if owns and current(duty, day):
            owners[fold(bare(records, duty.get("scopeOf")))] = bare(records, duty.get("assignedTo"))
    providing: dict[str, list[str]] = {}
    for delivered in records.get("Actual Service", []):
        if current(delivered, day):
            providing.setdefault(fold(bare(records, delivered.get("service"))), []).extend(
                fold(bare(records, r)) for r in delivered.get("providedBy") or []
            )
    hosts: dict[str, list[str]] = {}
    for role in records.get("Actual Resource Role", []):
        hosted = kind(records, role.get("roleKind")) in HOSTED
        if hosted and role.get("part") and current(role, day):
            hosts.setdefault(fold(bare(records, role["part"])), []).append(
                bare(records, role.get("whole"))
            )
    resources = by_name(records, "Actual Resource")
    versions = by_name(records, "Version")
    needs: dict[str, set[str]] = {}
    for link in records.get("Actual Resource Relationship", []):
        depends = kind(records, link.get("relationshipKind")) == "dependson"
        if depends and current(link, day):
            needs.setdefault(fold(bare(records, link.get("from"))), set()).add(
                fold(bare(records, link.get("to")))
            )
    names = {fold(str(s["Name"])): str(s["Name"]) for s in records.get("Service", [])}
    provided_by = {r: s for s, listed in providing.items() for r in listed}
    rows, left_out = [], []
    for service in records.get("Service", []):
        name, key = str(service["Name"]), fold(str(service["Name"]))
        if key not in owners:
            left_out.append(("Service", name, "it has no owner"))
            continue
        mine = providing.get(key, [])
        used = [
            versions.get(fold(bare(records, resources.get(r, {}).get("version"))), {}) for r in mine
        ]
        ends = sorted(str(v["supportEndsOn"]) for v in used if v.get("supportEndsOn"))
        named = [str(resources.get(r, {}).get("Name", r)) for r in mine]
        rows.append(
            (
                name,
                owners[key],
                LIST.join(
                    unique([h for r, n in zip(mine, named, strict=True) for h in hosts.get(r, [n])])
                ),
                LIST.join(unique([str(v.get("versionNumber") or "") for v in used])),
                ends[-1] if ends else "",
                LIST.join(
                    unique(
                        sorted(
                            {
                                names.get(provided_by[n], provided_by[n])
                                for r in mine
                                for n in needs.get(r, set())
                                if n in provided_by and provided_by[n] != key
                            }
                            | {
                                names.get(fold(s), s)
                                for s in (bare(records, d) for d in service.get("dependsOn") or [])
                                if fold(s) != key
                            }
                        )
                    )
                ),
                cell(service.get("criticality")),
            )
        )
    return sheet(
        "services.csv",
        ("Service", "Owner", "Host", "Version", "Support End", "Depends On", "Criticality"),
        rows,
        left_out,
    )


def interfaces(records: Records) -> Sheet:
    """Return the interfaces between kinds of software, a row per interface with both sides."""
    rows, left_out = [], []
    for interface in records.get("Resource Interface", []):
        name = str(interface["Name"])
        lacking = [a for a in ("fromComponent", "toComponent") if not interface.get(a)]
        if lacking:
            left_out.append(("Resource Interface", name, f"it states no {lacking[0]}"))
            continue
        rows.append(
            (
                name,
                bare(records, interface["fromComponent"]),
                bare(records, interface["toComponent"]),
            )
        )
    return sheet("interfaces.csv", ("Interface", "Side A", "Side B"), rows, left_out)


def in_library(place: str, library_folder: str | None) -> str:
    """Return a place with the library folder in front, unless it is a whole path already."""
    if not library_folder or place.startswith(("/", "\\")) or (len(place) > 1 and place[1] == ":"):
        return place
    return library_folder.rstrip("/\\") + "/" + place


def revisions(records: Records, library_folder: str | None = None) -> Sheet:
    """Return the approved document revisions, each with the library file that holds it.

    A revision counts where its state is one of `APPROVED`, a held library item that no other
    item replaced gives its file, and an Author responsibility names it. A place written from
    the library folder takes the folder in front, where one is named.
    """
    located: dict[str, str] = {}
    items = records.get("Library Item", [])
    replaced = {fold(bare(records, item["supersedes"])) for item in items if item.get("supersedes")}
    placed = [
        item
        for item in items
        if item.get("libraryLocation")
        and not item.get("removedDate")
        and fold(str(item["Name"])) not in replaced
    ]
    # An item of the document itself gives the place before a suite that lists the document.
    for item in placed:
        if item.get("document"):
            located.setdefault(fold(bare(records, item["document"])), str(item["libraryLocation"]))
    for item in placed:
        for title in (bare(records, d) for d in item.get("documents") or [] if d):
            located.setdefault(fold(title), str(item["libraryLocation"]))
    authors = {
        fold(bare(records, duty.get("scopeOf"))): bare(records, duty.get("assignedTo"))
        for duty in records.get("Actual Responsibility", [])
        if kind(records, duty.get("responsibility")) == "author" and duty.get("scopeOf")
    }
    rows, left_out = [], []
    for document in records.get("Information", []):
        name = str(document["Name"])
        if not document.get("revision"):
            continue
        state = bare(records, document.get("documentState"))
        if not state:
            left_out.append(("Information", name, "it states no documentState"))
        elif fold(state) not in APPROVED:
            reason = f"its documentState is {state}, which is before approval"
            left_out.append(("Information", name, reason))
        elif not document.get("publishDate"):
            left_out.append(("Information", name, "it states no publishDate"))
        elif fold(name) not in located:
            reason = "no held library item with a location names it"
            left_out.append(("Information", name, reason))
        elif not authors.get(fold(name)):
            left_out.append(("Information", name, "no Author responsibility names it"))
        else:
            rows.append(
                (
                    cell(document.get("documentNumber")) or name,
                    cell(document.get("title")) or name,
                    cell(document["revision"]),
                    cell(document["publishDate"]),
                    authors.get(fold(name), ""),
                    in_library(located[fold(name)], library_folder),
                )
            )
    return sheet(
        "document-revisions.csv",
        ("Document", "Title", "Revision", "Approved On", "Approved By", "File"),
        rows,
        left_out,
    )


def by_name(records: Records, type_name: str) -> dict[str, Record]:
    """Return a type's records by Name, case folded."""
    return {str(r["Name"]).casefold(): r for r in records.get(type_name, [])}


def value_of(found: dict[str, Record], reference: Any, attribute: str) -> str:
    """Return an attribute of the record a reference names, or empty where there is none."""
    record = found.get(str(reference).split(": ", 1)[-1].casefold()) if reference else None
    return cell(record.get(attribute)) if record else ""


def cdrls(records: Records) -> Sheet:
    """Return every contract's CDRLs, each by its number and its references' numbers."""
    contracts = by_name(records, "Contract")
    orders = by_name(records, "Delivery Order")
    clins = by_name(records, "CLIN")
    codes = by_name(records, "Charge Code")
    dids = by_name(records, "Data Item Description")
    rows: list[tuple[str, ...]] = []
    left_out = []
    for item in records.get("CDRL", []):
        name = str(item["Name"])
        if not item.get("cdrlNumber"):
            left_out.append(("CDRL", name, "it states no cdrlNumber"))
            continue
        contract = value_of(contracts, item.get("contract"), "Name")
        order = value_of(orders, item.get("deliveryOrder"), "Name")
        if contract and not value_of(contracts, item.get("contract"), "contractNumber"):
            left_out.append(("CDRL", name, f"its contract {contract} states no contractNumber"))
            continue
        if order and not value_of(orders, item.get("deliveryOrder"), "orderNumber"):
            left_out.append(("CDRL", name, f"its delivery order {order} states no orderNumber"))
            continue
        did = item.get("did")
        rows.append(
            (
                cell(item["cdrlNumber"]),
                cell(item.get("title")) or name,
                value_of(dids, did, "Name") or cell(did),
                value_of(contracts, item.get("contract"), "contractNumber"),
                value_of(orders, item.get("deliveryOrder"), "orderNumber"),
                cell(item.get("direction")),
                value_of(clins, item.get("clin"), "clinNumber"),
                value_of(codes, item.get("chargeCode"), "code"),
                value_of(dids, did, "revision"),
            )
        )
    rows.sort(key=lambda row: (row[3], row[4], row[0]))
    return Sheet(
        "cdrls.csv",
        (
            "CDRL",
            "Title",
            "DID",
            "Contract",
            "Delivery Order",
            "Direction",
            "CLIN",
            "Charge Code",
            "DID Revision",
        ),
        rows,
        sorted(left_out),
    )


def _names(value: Any) -> list[str]:
    """Return the names a reference or a list of references gives, in order."""
    items = value if isinstance(value, list) else cell(value).split(LIST)
    return [str(item).strip() for item in items if str(item).strip()]


def _key(reference: str) -> str:
    return reference.split(": ", 1)[-1].casefold()


def _supplied(
    records: Records, version: Record, missing: list[str]
) -> list[tuple[str, str, str, str, str]]:
    """Return a supplied row for each version made or received for the product version.

    Outcomes: a row for each version whose inVersion is the version, or the product version an
    increment belongs to, and whose origin is other than Built Here; a version with no origin
    has no row; one with no `of` is named in the missing list and has no row.
    """
    products = {str(version["Name"]).casefold()}
    if cell(version.get("increment")):
        number = cell(version.get("versionNumber")).rsplit(".", 1)[0]
        of = _key(cell(version.get("of")))
        products |= {
            str(v["Name"]).casefold()
            for v in records.get("Version", [])
            if _key(cell(v.get("of"))) == of and cell(v.get("versionNumber")) == number
        }
    rows = []
    for held in records.get("Version", []):
        origin = bare(records, held.get("origin"))
        if _key(cell(held.get("inVersion"))) not in products or not origin:
            continue
        if origin.casefold() == "built here":
            continue
        name = bare(records, held.get("of"))
        if not name:
            missing.append(f"no Version.of on {held['Name']}")
            continue
        rows.append(
            ("supplied", name, cell(held.get("versionNumber")), origin, "Version.inVersion")
        )
    return sorted(rows, key=lambda r: (r[1].casefold(), r[2]))


def _values_of(
    records: Records, release: Record
) -> tuple[list[tuple[str, str, str, str, str]], list[str]]:
    """Return a release's rows, without its tag, and the values its records lack."""
    infos = by_name(records, "Information")
    found: list[tuple[str, str, str, str, str]] = []
    missing: list[str] = []

    def field(label: str, value: str, record: str, where: str = "") -> None:
        if value:
            found.append(("field", label, value, "", record))
        else:
            missing.append(f"no {record}{where}")

    vdd = infos.get(_key(cell(release.get("versionDescriptionDocument"))))
    on_vdd = " on its version description document"
    if vdd is None:
        missing.append("no Release.versionDescriptionDocument")
    else:
        field("DocNumber", cell(vdd.get("documentNumber")), "Information.documentNumber", on_vdd)
        field("DocDate", cell(vdd.get("publishDate")), "Information.publishDate", on_vdd)
        cdrl = by_name(records, "CDRL").get(_key(cell(vdd.get("deliveredUnder"))))
        if cdrl is None:
            missing.append(f"no Information.deliveredUnder{on_vdd}")
        else:
            on_cdrl = " on its CDRL"
            orders = by_name(records, "Delivery Order")
            contracts = by_name(records, "Contract")
            field("CDRL", cell(cdrl.get("cdrlNumber")), "CDRL.cdrlNumber", on_cdrl)
            field(
                "DeliveryOrder",
                value_of(orders, cdrl.get("deliveryOrder"), "orderNumber"),
                "CDRL.deliveryOrder",
                on_cdrl,
            )
            field(
                "Contract",
                value_of(contracts, cdrl.get("contract"), "contractNumber"),
                "CDRL.contract",
                on_cdrl,
            )
    field("DiskDate", cell(release.get("diskDate")), "Release.diskDate")
    baseline = by_name(records, "Baseline").get(_key(cell(release.get("baseline"))))
    if baseline is None:
        missing.append("no Release.baseline")
        return found, missing
    versions = by_name(records, "Version")
    version = versions.get(_key(cell(baseline.get("version"))))
    if version is None:
        missing.append("no Baseline.version on its baseline")
    else:
        field("Version", cell(version.get("versionNumber")), "Version.versionNumber")
        others = [*_names(version.get("companionVersions")), *_names(version.get("centerVersion"))]
        for other in others:
            held = versions.get(_key(other))
            product = bare(records, held.get("of")) if held else ""
            number = cell(held.get("versionNumber")) if held else ""
            if product and number:
                found.append(("field", f"{product}_Version", number, "", "Version.versionNumber"))
            else:
                missing.append(f"no Version.versionNumber on {other}")
    for component in _names(baseline.get("components")):
        found.append(("component", bare(records, component), "", "", "Baseline.components"))
    if version is not None:
        found += _supplied(records, version, missing)
    for document in _names(baseline.get("documents")):
        held = infos.get(_key(document))
        if held is None:
            missing.append(f"no Information record {document}")
            continue
        kind = bare(records, held.get("documentType"))
        title = cell(held.get("title"))
        revision = cell(held.get("revision"))
        number = cell(held.get("documentNumber")) or str(held["Name"])
        detail = f"{kind}: {title}" if kind and title else kind or title
        found.append(("document", number, revision, detail, "Information.revision"))
        if kind and revision:
            found.append(("field", f"{kind} Rev", revision, "", "Information.revision"))
    return found, missing


def release_values(records: Records) -> Sheet:
    """Return the values of each tagged release's version description, a row for each.

    Outcomes: under each tag the release names, a field row for each value the description
    states, a component row for each component of its baseline, a supplied row for each version
    supplied for its product version, and a document row for each document of its baseline; a
    release with no tag is no release cm-kit tracks and has no row; a value the records lack is
    named with the attribute that would give it.
    """
    rows: list[tuple[str, ...]] = []
    left_out: list[tuple[str, str, str]] = []
    for release in records.get("Release", []):
        tags = _names(release.get("releaseTags"))
        if not tags:
            continue
        found, missing = _values_of(records, release)
        rows += [(tag, *row) for tag in tags for row in found]
        left_out += [("Release", str(release["Name"]), why) for why in missing]
    return sheet(
        "release-values.csv",
        ("Tag", "Part", "Name", "Value", "Detail", "Record"),
        rows,
        left_out,
    )


def text_of(found: Sheet) -> str:
    """Return a sheet as CSV text, its header first."""
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\r\n")
    writer.writerow(found.header)
    writer.writerows(found.rows)
    return out.getvalue()
