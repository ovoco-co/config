"""The exchange's files loaded by cm-kit's own commands."""

import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest
from toml_text import toml_string

from cmdbkit import cli

ROOT = Path(__file__).resolve().parents[2]
# The cm installed in the one environment beside the tests, from this repository.
CM = Path(sys.executable).parent / ("cm.exe" if sys.platform == "win32" else "cm")
pytestmark = pytest.mark.integration


def cm(folder: Path, *words: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [str(CM), "--workspace", str(folder), *words], capture_output=True, text=True, check=False
    )


def test_cm_kit_loads_the_installs_services_interfaces_cdrls_and_release_values_with_no_skipped_row(
    tmp_path: Path,
) -> None:
    workspace = tmp_path / "cmdb"
    workspace.mkdir()
    (workspace / "settings.toml").write_text(f"""
[workspace]
name = "local"
network = "unclassified"

[database]
server = "127.0.0.1"
name = "CM"

[model]
folder = {toml_string(ROOT / "schema" / "uaf")}
""")
    out = tmp_path / "exchange"
    assert cli.main(["--workspace", str(workspace), "exchange", "write", "--out", str(out)]) in (
        0,
        1,
    )
    cmkit = tmp_path / "cm-kit"
    cmkit.mkdir()
    (cmkit / "settings.toml").write_text('[workspace]\nname = "local"\nnetwork = "unclassified"\n')
    assert cm(cmkit, "record", "create").returncode == 0
    for words in (
        ("install", "expect", "install-expected.csv"),
        ("service", "register", "services.csv"),
        ("excerpt", "interfaces", "interfaces.csv"),
        ("document", "cdrls", "cdrls.csv"),
        ("release", "values", "release-values.csv"),
    ):
        loaded = cm(cmkit, *words[:2], str(out / words[2]))
        assert loaded.returncode == 0, loaded.stdout + loaded.stderr
        assert "Skipped: none" in loaded.stdout, loaded.stdout
    listed = cm(cmkit, "document", "cdrls", str(out / "cdrls.csv"))
    assert "Kept: 26" in listed.stdout, listed.stdout


def test_cm_kit_loads_the_supplied_part_of_a_release_with_no_skipped_row(tmp_path: Path) -> None:
    import csv
    import json
    import shutil

    model = tmp_path / "uaf"
    shutil.copytree(ROOT / "schema" / "uaf", model)
    versions = model / "data" / "version.json"
    held = json.loads(versions.read_text())
    held.append(
        {
            "Name": "SQL Server 16.0 for PLN 6.0.0",
            "of": "SQL Server",
            "versionNumber": "16.0.1000",
            "inVersion": "PLN 6.0.0",
            "origin": "COTS",
        }
    )
    versions.write_text(json.dumps(held, indent=2))
    workspace = tmp_path / "cmdb"
    workspace.mkdir()
    (workspace / "settings.toml").write_text(
        f'[workspace]\nname = "local"\nnetwork = "unclassified"\n'
        f'[database]\nserver = "127.0.0.1"\nname = "CM"\n[model]\nfolder = {toml_string(model)}\n'
    )
    out = tmp_path / "exchange"
    assert cli.main(["--workspace", str(workspace), "exchange", "write", "--out", str(out)]) in (
        0,
        1,
    )
    with (out / "release-values.csv").open(newline="") as f:
        supplied = [r for r in csv.DictReader(f) if r["Part"] == "supplied"]
    assert [(r["Tag"], r["Name"], r["Value"], r["Detail"]) for r in supplied] == [
        ("Release-8.0.0.2-FR-B1", "SQL Server", "16.0.1000", "COTS")
    ]
    cmkit = tmp_path / "cm-kit"
    cmkit.mkdir()
    (cmkit / "settings.toml").write_text('[workspace]\nname = "local"\nnetwork = "unclassified"\n')
    assert cm(cmkit, "record", "create").returncode == 0
    loaded = cm(cmkit, "release", "values", str(out / "release-values.csv"))
    assert loaded.returncode == 0, loaded.stdout + loaded.stderr
    assert "Skipped: none" in loaded.stdout, loaded.stdout


def test_a_receipt_cm_kit_records_becomes_a_library_item_and_receipt_the_check_passes(
    tmp_path: Path,
) -> None:
    import shutil

    cmkit = tmp_path / "cm-kit"
    cmkit.mkdir()
    (cmkit / "settings.toml").write_text('[workspace]\nname = "local"\nnetwork = "south"\n')
    assert cm(cmkit, "record", "create").returncode == 0
    received = tmp_path / "received"
    received.mkdir()
    (received / "setup.txt").write_text("setup\n")
    made = cm(
        cmkit,
        "transfer",
        "receipt",
        str(received),
        "--sender",
        "Example Integrator Two",
        "--received-by",
        "Teagan Upton",
        "--accepted-against",
        "The delivery manifest",
        "--check",
        "virus scan: pass",
    )
    assert made.returncode == 0, made.stdout + made.stderr
    reference = made.stdout.split()[1]
    (tmp_path / "receipts.json").write_text(cm(cmkit, "--json", "transfer", "receipts").stdout)
    items = cm(cmkit, "--json", "transfer", "receipts", "--reference", reference).stdout
    (tmp_path / "items.json").write_text(items)
    workspace = tmp_path / "cmdb"
    workspace.mkdir()
    data = workspace / "data"
    shutil.copytree(ROOT / "schema" / "uaf" / "data", data)
    (workspace / "settings.toml").write_text(f"""
[workspace]
name = "local"
network = "south"

[database]
server = "127.0.0.1"
name = "CM"

[model]
folder = {toml_string(ROOT / "schema" / "uaf")}
data = {toml_string(data)}
""")
    words = [
        "--workspace",
        str(workspace),
        "library",
        "receipt",
        reference,
        str(tmp_path / "receipts.json"),
        str(tmp_path / "items.json"),
        "--item",
        "PLN 6.0.0 received setup",
        "--version",
        "PLN 6.0.0",
        "--location",
        f"dml/pln/scm-baseline-library/received/{reference}/",
    ]
    assert cli.main(words) == 0
    assert cli.main(["--workspace", str(workspace), "records", "check"]) == 0


def test_the_people_command_reads_the_account_files_cm_kit_s_export_writes(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    workspace = tmp_path / "cmdb"
    words = ["start", str(workspace), "--model", str(ROOT / "schema" / "uaf"), "--name", "local"]
    assert cli.main([*words, "--network", "n", "--server", "127.0.0.1", "--database", "CM"]) == 0
    cmkit = tmp_path / "cm-kit"
    cmkit.mkdir()
    (cmkit / "settings.toml").write_text('[workspace]\nname = "local"\nnetwork = "unclassified"\n')
    assert cm(cmkit, "record", "create").returncode == 0
    store = sqlite3.connect(cmkit / "record.db")
    store.execute(
        "INSERT INTO account (unique_name, display_name) VALUES (?, ?)",
        ("EXAMPLE\\kim.vale", 'Vale, Kim "KV"'),
    )
    store.execute(
        "INSERT INTO group_member (group_name, unique_name) VALUES (?, ?)",
        ("Contributors", "EXAMPLE\\kim.vale"),
    )
    store.commit()
    store.close()
    exported = cm(cmkit, "record", "export", "--type", "account", "--type", "group_member")
    assert exported.returncode == 0, exported.stdout + exported.stderr
    book = tmp_path / "people.xlsx"
    capsys.readouterr()
    folder = cmkit / "output" / "records"
    words = ["--workspace", str(workspace), "exchange", "people", str(folder), "--out", str(book)]
    assert cli.main(words) == 0
    out = capsys.readouterr().out
    assert "Read account.csv: 1 account. Read group_member.csv: 1 membership" in out
    assert 'EXAMPLE\\kim.vale for Vale, Kim "KV", proposed, in Contributors' in out
    assert cli.main(["--workspace", str(workspace), "workbooks", "read", str(book)]) == 0
    assert cli.main(["--workspace", str(workspace), "records", "check"]) == 0
