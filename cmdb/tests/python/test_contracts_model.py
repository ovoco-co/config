from pathlib import Path
from typing import Any

import pytest

from cmdbkit import model
from cmdbkit.records import files, rows

ROOT = Path(__file__).resolve().parents[2]
KIT_MODEL = ROOT / "schema" / "uaf"
OLD, SUB = "N00000-26G0001", "4400-2119"
NEW_TYPES = ("Contract", "Delivery Order", "CLIN", "Data Item Description", "Charge Code")
LISTS = {
    "Contract Status": {"Active", "Closed"},
    "Charge Code Status": {"Open", "Closed"},
    "CLIN Contract Type": {"FFP", "CPFF", "T&M", "Cost"},
}
NUMBERS = [
    *(f"A00{n}" for n in "123456789ABCDEFGHJKLMNPQR"),
    "SUB-001",
]
KEPT_DIDS = {
    "A00A": "DI-MGMT-80227",
    "A00J": "DI-MGMT-81468",
    "A00L": "DI-SESS-80858C",
    "A00N": None,
    "A00P": None,
    "A00Q": None,
}


@pytest.fixture(scope="module")
def kit() -> tuple[model.Model, dict[str, list[dict[str, Any]]]]:
    found_model = model.load(KIT_MODEL)
    return found_model, files.read(found_model, KIT_MODEL / "data").records


def named(records: dict[str, list[dict[str, Any]]], type_name: str) -> dict[str, dict[str, Any]]:
    return {r["Name"]: r for r in records.get(type_name, [])}


def test_the_contract_types_are_under_deliverables_and_their_lists_under_lookups(
    kit: tuple[model.Model, dict[str, list[dict[str, Any]]]],
) -> None:
    found_model, records = kit
    parents = {e["name"]: e.get("parent") for e in found_model.structure}
    assert {t: parents[t] for t in NEW_TYPES} == dict.fromkeys(NEW_TYPES, "Deliverables")
    for name, values in LISTS.items():
        assert parents[name] == "Lookup Types"
        assert {r["Name"] for r in records[name]} == values


def test_a_cdrl_references_its_contract_order_did_clin_and_charge_code_and_agrees_on_them(
    kit: tuple[model.Model, dict[str, list[dict[str, Any]]]],
) -> None:
    cdrl = kit[0].attributes["CDRL"]
    assert {a: cdrl[a]["referenceType"] for a in ("contract", "deliveryOrder", "did")} == {
        "contract": "Contract",
        "deliveryOrder": "Delivery Order",
        "did": "Data Item Description",
    }
    assert (cdrl["clin"]["referenceType"], cdrl["chargeCode"]["referenceType"]) == (
        "CLIN",
        "Charge Code",
    )
    assert [cdrl[a].get("identity") for a in ("contract", "deliveryOrder", "cdrlNumber")] == [
        1,
        2,
        3,
    ]
    assert cdrl["deliveryOrder"]["agreesOn"] == ["contract"]
    assert cdrl["clin"]["agreesOn"] == ["contract", "deliveryOrder"]
    assert cdrl["chargeCode"]["agreesOn"] == ["contract", "deliveryOrder", "clin"]


def test_the_contract_and_order_load_before_the_records_whose_identity_names_them(
    kit: tuple[model.Model, dict[str, list[dict[str, Any]]]],
) -> None:
    placed = rows.order(kit[0])
    for later in ("CDRL", "CLIN"):
        assert placed.index("Contract") < placed.index("Delivery Order") < placed.index(later)


def test_each_name_is_made_from_the_record_s_numbers(
    kit: tuple[model.Model, dict[str, list[dict[str, Any]]]],
) -> None:
    records = kit[1]
    orders = named(records, "Delivery Order")
    for contract in records["Contract"]:
        assert contract["Name"] == contract["contractNumber"]
    for order in orders.values():
        assert order["Name"] == f"{order['contract']} {order['orderNumber']}"
    for clin in records["CLIN"]:
        assert clin["Name"] == f"{clin['deliveryOrder']} CLIN {clin['clinNumber']}"
    for code in records["Charge Code"]:
        assert code["Name"] == code["code"]
    for did in records["Data Item Description"]:
        assert did["Name"] == did["didNumber"] + did.get("revision", "")
    for cdrl in records["CDRL"]:
        assert cdrl["Name"] == f"{cdrl['deliveryOrder']} {cdrl['cdrlNumber']} {cdrl['title']}"


def test_the_old_contract_and_the_subcontract_are_closed_with_their_made_up_values(
    kit: tuple[model.Model, dict[str, list[dict[str, Any]]]],
) -> None:
    records = kit[1]
    contracts = named(records, "Contract")
    assert {
        n: (c["customer"], c["contractor"], c["periodStart"], c["periodEnd"], c["status"])
        for n, c in contracts.items()
    } == {
        OLD: ("Office Alpha", "Example Solutions", "2000-01-01", "2026-09-30", "Closed"),
        SUB: ("Example Solutions", "Example Integrator Two", "2000-01-01", "2026-09-30", "Closed"),
    }
    assert {
        n: (o["periodStart"], o["periodEnd"]) for n, o in named(records, "Delivery Order").items()
    } == {
        f"{OLD} 26F0001": ("2000-01-01", "2026-09-30"),
        f"{SUB} 0001": ("2000-01-01", "2026-09-30"),
    }
    assert {
        n: (c.get("contractType"), c.get("notSeparatelyPriced", False), c["status"])
        for n, c in named(records, "CLIN").items()
    } == {
        f"{OLD} 26F0001 CLIN 0001": ("CPFF", False, "Closed"),
        f"{OLD} 26F0001 CLIN 0002": (None, True, "Closed"),
        f"{OLD} 26F0001 CLIN 0003": ("Cost", False, "Closed"),
        f"{SUB} 0001 CLIN 0001": (None, True, "Closed"),
    }
    assert {n: c["status"] for n, c in named(records, "Charge Code").items()} == {
        "FAKE.26G0001.26F0001.0001.ENG": "Closed",
        "FAKE.26G0001.26F0001.0002.CM": "Closed",
        "FAKE.26G0001.26F0001.0003.TRV": "Closed",
        "FAKE.4400-2119.0001.0001.DATA": "Closed",
    }


def test_a_closed_contract_states_its_period_end(
    kit: tuple[model.Model, dict[str, list[dict[str, Any]]]],
) -> None:
    for contract in kit[1]["Contract"]:
        assert contract["status"] != "Closed" or contract.get("periodEnd")


def test_every_cdrl_keeps_its_number_and_names_its_contract_s_data_clin_and_charge_code(
    kit: tuple[model.Model, dict[str, list[dict[str, Any]]]],
) -> None:
    cdrls = {c["cdrlNumber"]: c for c in kit[1]["CDRL"]}
    assert sorted(cdrls) == sorted(NUMBERS)
    for number, cdrl in cdrls.items():
        if number == "SUB-001":
            expected = (
                SUB,
                f"{SUB} 0001",
                f"{SUB} 0001 CLIN 0001",
                "FAKE.4400-2119.0001.0001.DATA",
            )
        else:
            expected = (
                OLD,
                f"{OLD} 26F0001",
                f"{OLD} 26F0001 CLIN 0002",
                "FAKE.26G0001.26F0001.0002.CM",
            )
        assert (cdrl["contract"], cdrl["deliveryOrder"], cdrl["clin"], cdrl["chargeCode"]) == (
            expected
        )


def test_the_cdrls_keep_their_dids_and_each_did_is_a_record(
    kit: tuple[model.Model, dict[str, list[dict[str, Any]]]],
) -> None:
    cdrls = {c["cdrlNumber"]: c for c in kit[1]["CDRL"]}
    assert {n: cdrls[n].get("did") for n in KEPT_DIDS} == KEPT_DIDS
    dids = named(kit[1], "Data Item Description")
    assert {c["did"] for c in cdrls.values() if c.get("did")} == set(dids)


def test_every_made_up_value_says_it_is_fake(
    kit: tuple[model.Model, dict[str, list[dict[str, Any]]]],
) -> None:
    for type_name in ("Contract", "Delivery Order", "CLIN", "Charge Code"):
        for record in kit[1][type_name]:
            assert "fake" in record["description"].lower(), record["Name"]
    assert all(c["code"].startswith("FAKE.") for c in kit[1]["Charge Code"])
