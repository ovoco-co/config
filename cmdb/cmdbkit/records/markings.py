"""The marking of a whole, at least as restrictive as each of its parts."""


from cmdbkit.records.files import Finding, Found, Record
from cmdbkit.tables.plan import typed_of

RULE = "marked below a part"
TYPES = ["Software", "Information", "Version", "Security Level"]


def _fold(value: object) -> str:
    return typed_of(value, TYPES)[1].casefold() if isinstance(value, str) else ""


def _levels(found: Found) -> dict[str, int]:
    """Return each Security Level's sequence by folded Name, for the levels that state one."""
    return {
        _fold(level["Name"]): int(level["sequence"])
        for level in found.records.get("Security Level", [])
        if isinstance(level.get("sequence"), int)
    }


def _marked(records: list[Record]) -> dict[str, str]:
    return {
        _fold(r.get("Name")): str(r["classification"]) for r in records if r.get("classification")
    }


def findings(found: Found) -> list[Finding]:
    """Return a finding for each Version whose classification is below one of its parts'.

    Outcomes: a Version's parts are the Software its `components` names and each Information
    whose `version` names it; a part above the Version's level gives a finding naming the part;
    a Version or a part with no classification, or a level with no sequence, gives none.
    """
    levels = _levels(found)
    software = _marked(found.records.get("Software", []))
    documents: dict[str, list[tuple[str, str]]] = {}
    for doc in found.records.get("Information", []):
        if doc.get("classification") and doc.get("version"):
            documents.setdefault(_fold(doc["version"]), []).append(
                (str(doc["Name"]), str(doc["classification"]))
            )
    result = []
    for version in found.records.get("Version", []):
        own = levels.get(_fold(version.get("classification")))
        if own is None:
            continue
        parts = [
            (str(name), software[_fold(name)])
            for name in version.get("components") or []
            if _fold(name) in software
        ] + documents.get(_fold(version.get("Name")), [])
        for name, level in parts:
            if levels.get(_fold(level), 0) > own:
                result.append(
                    Finding(
                        "Version",
                        str(version["Name"]),
                        RULE,
                        f"{name} is {level}, above the version's {version['classification']}",
                    )
                )
    return result
