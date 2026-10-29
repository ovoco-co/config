import json
import re
from pathlib import Path

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "warehouse"
SCRIPTS = ("cm.sql", "wh-cmdb-kit.sql")
BRACKETED = re.compile(r"\[[^\]]*\]")
COMMENT = re.compile(r"--[^\n]*")
STRING = re.compile(r"N'(?:[^']|'')*'")


def statements(name: str) -> str:
    """Return a script's text with bracketed names, comments, and strings taken out."""
    text = BRACKETED.sub("", (FIXTURES / name).read_text(encoding="utf-8"))
    return STRING.sub("", COMMENT.sub("", text))


def test_no_fixture_inserts_a_row() -> None:
    for name in SCRIPTS:
        assert (FIXTURES / name).is_file(), name
        assert not re.search(r"\bINSERT\b", statements(name), re.IGNORECASE), name


def test_no_fixture_chooses_or_creates_a_database() -> None:
    for name in SCRIPTS:
        text = statements(name)
        assert not re.search(r"^\s*USE\s", text, re.IGNORECASE | re.MULTILINE), name
        assert not re.search(r"^\s*CREATE\s+DATABASE\s", text, re.IGNORECASE | re.MULTILINE), name


def test_no_fixture_statement_names_a_host_or_another_database() -> None:
    for name in SCRIPTS:
        dotted = re.findall(r"\b[a-z0-9-]+(?:\.[a-z0-9-]+)+\b", statements(name), re.IGNORECASE)
        assert [d for d in dotted if not d.lower().startswith("sys.")] == [], name


def test_no_fixture_names_an_address_a_host_or_a_path_even_in_a_comment() -> None:
    for name in SCRIPTS:
        text = BRACKETED.sub("", (FIXTURES / name).read_text(encoding="utf-8"))
        assert not re.search(r"\b\d{1,3}(?:\.\d{1,3}){3}\b", text), name
        assert re.findall(r"\b[a-z0-9-]+(?:\.[a-z0-9-]+){2,}\b", text, re.IGNORECASE) == [], name
        assert not re.search(r"[A-Za-z]:\\|\\\\", text), name


def test_every_table_a_fixture_names_is_in_cm_or_wh() -> None:
    named: dict[str, set[str]] = {}
    for name in SCRIPTS:
        text = (FIXTURES / name).read_text(encoding="utf-8")
        schemas = set(re.findall(r"\[([^\]]+)\]\.\[[^\]]+\]", text))
        named[name] = schemas | set(re.findall(r"@level0name = N'([^']*)'", text))
    assert named == {"cm.sql": {"cm"}, "wh-cmdb-kit.sql": {"wh"}}


def test_every_table_the_catalog_fixture_names_is_one_cm_sql_makes_in_cm() -> None:
    made = set(re.findall(r"CREATE TABLE \[cm\]\.\[([^\]]+)\]", (FIXTURES / "cm.sql").read_text()))
    found = json.loads((FIXTURES / "catalog.json").read_text(encoding="utf-8"))
    named = {
        row[0]
        for key, rows in found.items()
        if key not in ("schemas", "written_by")
        for row in rows
    }
    assert named and named <= made


def test_cm_sql_has_the_contract_tables_cdrl_refers_to() -> None:
    text = (FIXTURES / "cm.sql").read_text(encoding="utf-8")
    assert text.startswith("-- Written by CMDB-kit 8ce30d3e4, cmdb tables script --empty")
    referred = set(
        re.findall(
            r"ALTER TABLE \[cm\]\.\[cdrl\] ADD CONSTRAINT \[\w+\] FOREIGN KEY \(\[\w+\]\)"
            r" REFERENCES \[cm\]\.\[(\w+)\]",
            text,
        )
    )
    assert {"contract", "delivery_order", "clin", "data_item_description", "charge_code"} <= (
        referred
    )


def test_cm_sql_has_each_cm_table_a_dimension_reads() -> None:
    made = set(re.findall(r"CREATE TABLE \[cm\]\.\[([^\]]+)\]", (FIXTURES / "cm.sql").read_text()))
    read = {
        "system",
        "software",
        "version",
        "actual_location",
        "fielded_capability",
        "capability_configuration",
        "information",
        "service",
    }
    assert read <= made
    assert not {"product", "product_component", "deployment_site", "site_system"} & made


def test_wh_cmdb_kit_sql_names_the_cmdb_kit_that_wrote_it() -> None:
    text = (FIXTURES / "wh-cmdb-kit.sql").read_text(encoding="utf-8")
    assert text.startswith("-- Written by CMDB-kit 8ce30d3e4, cmdb warehouse tables script --empty")
