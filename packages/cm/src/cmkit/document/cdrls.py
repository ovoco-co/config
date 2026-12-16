"""The contract's CDRL list, read from the CMDB: for the submissions check and the evidence."""

from dataclasses import dataclass

from cmkit import sheet
from cmkit.database import cmdb, records


@dataclass(frozen=True)
class Cdrl:
    """One CDRL of a contract and delivery order, as the CMDB keeps it."""

    cdrl: str
    title: str
    did: str
    contract: str
    delivery_order: str
    direction: str
    clin: str
    charge_code: str
    did_revision: str


Key = tuple[str, str, str]


def held() -> dict[Key, Cdrl]:
    """Return the CMDB's CDRLs by contract, order and number, each spelled in any capitals.

    Outcomes: a row with no CDRL number is left out, and a number met again on the same contract
    and order keeps its first row.
    """
    found: dict[Key, Cdrl] = {}
    for cells in records.current().cmdb.sheet(cmdb.CDRLS):
        at = (
            sheet.key(cells["Contract"]),
            sheet.key(cells["Delivery Order"]),
            sheet.key(cells["CDRL"]),
        )
        if not at[2] or at in found:
            continue
        found[at] = Cdrl(
            cells["CDRL"].strip(),
            cells["Title"],
            cells["DID"],
            cells["Contract"].strip(),
            cells["Delivery Order"].strip(),
            cells["Direction"],
            cells["CLIN"],
            cells["Charge Code"],
            cells["DID Revision"],
        )
    return found


def by_number() -> dict[str, list[tuple[str, str]]] | None:
    """Return each CDRL number's contracts and orders; None where the CMDB keeps no CDRL.

    A program that tracks no CDRLs in the CMDB has its submissions left unchecked against them.
    """
    listed = held()
    if not listed:
        return None
    found: dict[str, list[tuple[str, str]]] = {}
    for (_, _, number), cdrl in sorted(listed.items()):
        found.setdefault(number, []).append((cdrl.contract, cdrl.delivery_order))
    return found
