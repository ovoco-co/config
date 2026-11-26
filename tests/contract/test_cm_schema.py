"""The warehouse and the platform module read the cm tables as the CMDB module builds them."""

import json
import os
import shutil
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from cmkit import cli, settings
from cmkit.warehouse import command, plan
from tests.integration.test_warehouse import create, drop, section, workspace

pytestmark = pytest.mark.contract

MODEL = Path(__file__).resolve().parents[2] / "cmdb" / "schema" / "uaf"


def data(type_file: str) -> list[dict[str, Any]]:
    found: list[dict[str, Any]] = json.loads(
        (MODEL / "data" / type_file).read_text(encoding="utf-8")
    )
    return found


@pytest.fixture(scope="module")
def cm_database(tmp_path_factory: pytest.TempPathFactory) -> Iterator[str]:
    """A database with the cm tables built and loaded by the CMDB module's own commands."""
    name = create("cmkit_contract")
    folder = tmp_path_factory.mktemp("cmdb")
    shutil.copytree(MODEL / "data", folder / "data")
    found = section()
    password = found.get("password_variable", "CM_WAREHOUSE_PASSWORD")
    (folder / "settings.toml").write_text(
        "\n".join(
            [
                "[workspace]",
                'name = "Contract"',
                'network = "unclassified"',
                "",
                "[database]",
                f'server = "{found["server"]}"',
                f"port = {int(found.get('port', 1433))}",
                f'name = "{name}"',
                f'user = "{found["user"]}"',
                f'password_variable = "{password}"',
                "",
                "[model]",
                f"folder = {json.dumps(MODEL.as_posix())}",
                'data = "data"',
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    try:
        for words in (["tables", "apply"], ["records", "load"]):
            assert cli.main(["cmdb", "--workspace", str(folder), *words]) == 0, words
        yield name
    finally:
        drop(name)


def test_the_warehouse_plans_its_tables_from_the_cm_tables_the_cmdb_builds(
    tmp_path: Path, cm_database: str, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = workspace(tmp_path, cm_database)
    code = cli.main(["--workspace", str(folder), "warehouse", "tables", "plan"])
    out = capsys.readouterr().out
    assert code == 0
    assert f"{cm_database}: " in out


def test_the_warehouse_reads_each_dimension_s_records_from_the_cm_tables(
    tmp_path: Path, cm_database: str
) -> None:
    found = settings.load(workspace(tmp_path, cm_database))
    planned = plan.plan(command.cm_listing(found, os.environ), found.warehouse_schema)
    records = command.cm_records(found, os.environ, planned)
    assert sum(len(rows) for rows in records.values()) > 0


def test_the_platform_module_reads_each_baseline_with_its_lists_in_order(
    tmp_path: Path, cm_database: str
) -> None:
    from cm_platform import baselines

    found = settings.load(workspace(tmp_path, cm_database))
    read = baselines.cm_records(found, os.environ)
    by_name = {record["Name"]: record for record in read["baseline"]}
    assert set(by_name) == {record["Name"] for record in data("baseline.json")}
    for record in data("baseline.json"):
        for attribute in ("componentInstances", "documents"):
            assert by_name[record["Name"]][attribute] == record.get(attribute, []), attribute
    assert {v["Name"] for v in read["version"]} == {v["Name"] for v in data("version.json")}
