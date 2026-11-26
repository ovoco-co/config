import json
from pathlib import Path

import pytest
from toml_text import toml_string

from cmdbkit import cli
from cmdbkit.sources import exports, text
from cmdbkit.workbooks import xlsx

ROOT = Path(__file__).resolve().parents[2]
SPDX = {
    "spdxVersion": "SPDX-2.3",
    "name": "Product X 8.0.0",
    "packages": [
        {
            "SPDXID": "SPDXRef-Route-Planner",
            "name": "Route Planner",
            "versionInfo": "b412",
            "supplier": "Organization: Example Supplier",
            "originator": "NOASSERTION",
            "licenseConcluded": "MIT",
            "checksums": [{"algorithm": "SHA256", "checksumValue": "ab12"}],
            "externalRefs": [
                {"referenceType": "purl", "referenceLocator": "pkg:generic/route-planner@b412"}
            ],
            "downloadLocation": "NOASSERTION",
        }
    ],
}
CYCLONEDX = {
    "bomFormat": "CycloneDX",
    "specVersion": "1.5",
    "components": [
        {
            "bom-ref": "pkg:npm/left-pad@1.3.0",
            "name": "left-pad",
            "version": "1.3.0",
            "type": "library",
            "supplier": {"name": "Example Supplier"},
            "licenses": [{"license": {"id": "WTFPL"}}],
            "hashes": [{"alg": "SHA-256", "content": "cd34"}],
            "purl": "pkg:npm/left-pad@1.3.0",
        }
    ],
}


def test_an_spdx_file_is_a_table_of_its_packages_with_plain_suppliers_and_checksums() -> None:
    title, rows = exports.table_of(json.dumps(SPDX))
    assert title == "SPDX-2.3 packages of Product X 8.0.0"
    assert rows[0] == list(exports.SPDX_HEADS)
    assert rows[1] == [
        "SPDXRef-Route-Planner",
        "Route Planner",
        "b412",
        "Example Supplier",
        "",
        "MIT",
        "sha256:ab12",
        "pkg:generic/route-planner@b412",
        "",
        "",
    ]


def test_a_cyclonedx_file_is_a_table_of_its_components() -> None:
    title, rows = exports.table_of(json.dumps(CYCLONEDX))
    assert title == "CycloneDX 1.5 components"
    assert rows[1][:8] == [
        "pkg:npm/left-pad@1.3.0",
        "left-pad",
        "1.3.0",
        "",
        "library",
        "Example Supplier",
        "WTFPL",
        "sha256:cd34",
    ]


def test_a_list_of_records_is_a_table_of_their_keys_a_nested_value_as_json() -> None:
    hosts = [{"host": "planner-01", "os": "RHEL 9"}, {"host": "planner-02", "tags": ["a", "b"]}]
    title, rows = exports.table_of(json.dumps({"results": hosts}))
    assert title == "2 records"
    assert rows == [
        ["host", "os", "tags"],
        ["planner-01", "RHEL 9", None],
        ["planner-02", None, '["a", "b"]'],
    ]
    with pytest.raises(exports.NotATable, match="not a list of records"):
        exports.table_of(json.dumps({"setting": 1}))
    with pytest.raises(exports.NotATable, match="not JSON"):
        exports.table_of("{")


def test_the_text_of_an_export_opens_with_what_it_is_and_gives_its_table(tmp_path: Path) -> None:
    path = tmp_path / "release.spdx.json"
    path.write_text(json.dumps(SPDX), encoding="utf-8")
    lines = text.lines_of(path)
    assert lines is not None
    assert lines[:3] == [
        "# SPDX-2.3 packages of Product X 8.0.0",
        "",
        text.table_row(list(exports.SPDX_HEADS)),
    ]
    assert "| SPDXRef-Route-Planner | Route Planner | b412 |" in lines[4]


def test_a_bill_of_materials_comes_in_as_versions_by_the_table_route(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "trial" / "files").mkdir(parents=True)
    (tmp_path / "trial" / "files" / "release.spdx.json").write_text(
        json.dumps(SPDX), encoding="utf-8"
    )
    (tmp_path / "trial" / "files" / "settings.json").write_text('{"a": 1}', encoding="utf-8")
    (tmp_path / "settings.toml").write_text(f"""
[workspace]
name = "local"
network = "unclassified"

[database]
server = "127.0.0.1"
port = 1
name = "CM"
user = "cmdbkit"

[model]
folder = {toml_string(ROOT / "schema" / "uaf")}
""")

    def run(*words: str) -> int:
        return cli.main(["--workspace", str(tmp_path), "trial", *words])

    assert run("text") == 0
    assert (
        "settings.json: not read; a JSON file that is not a list of records"
        in capsys.readouterr().out
    )
    assert run("tables", "--types", "Version") == 0
    path = tmp_path / "trial" / "tables.xlsx"
    sheets = xlsx.read(path)
    layout = next(r[0] for r in sheets[1].rows[1:] if "SPDXID" in r)
    sheets[0].rows[1:] = [
        [layout, "Version", "Name", "{Name} {Version}"],
        [layout, "Version", "versionNumber", "{Version}"],
        [layout, "Version", "checksum", "{Checksum}"],
    ]
    xlsx.write(path, sheets)
    assert run("rows") == 0
    versions = json.loads((tmp_path / "trial" / "data" / "version.json").read_text())
    assert versions == [
        {"Name": "Route Planner b412", "versionNumber": "b412", "checksum": "sha256:ab12"}
    ]
    capsys.readouterr()
    assert run("check") == 0
    assert "0 not on their lines" in capsys.readouterr().out
