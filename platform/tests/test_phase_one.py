"""The platform package: its module, its settings sections, and its list and show of baselines."""

import json
import re
import sys
from pathlib import Path

import pytest

from cmkit import api, cli, extensions, settings

PACKAGE_ROOT = Path(__file__).resolve().parents[1]
FIXTURES = PACKAGE_ROOT.parent / "tests" / "fixtures" / "settings_joined"
PLATFORM = """
[platform]
fielded_system = "Fielded Platform"
lab_system = "Development Lab"
ccb = "Program Office CCB"
chief_engineer = "Program Chief Engineer"
issm = "Lab ISSM"
isso = "Lab ISSO"
"""


class FakeClient:
    def __init__(self, collection: str, token: str) -> None:
        del collection, token

    def file_text(self, project: str, repository_id: str, path: str, branch: str) -> str | None:
        return None


@pytest.fixture(autouse=True)
def platform_installed(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> object:
    """Install the package through its entry point, as pip would."""
    site = tmp_path / "site"
    info = site / "cm_kit_platform-0.2.0.dist-info"
    info.mkdir(parents=True)
    (info / "METADATA").write_text("Metadata-Version: 2.1\nName: cm-kit-platform\nVersion: 0.2.0\n")
    (info / "entry_points.txt").write_text("[cm.modules]\nplatform = cm_platform\n")
    monkeypatch.syspath_prepend(str(site))
    monkeypatch.syspath_prepend(str(PACKAGE_ROOT))
    monkeypatch.setenv("CM_TOKEN", "t")
    monkeypatch.setattr(api, "SettingsClient", FakeClient)
    for name in [m for m in sys.modules if m.startswith("cm_platform")]:
        monkeypatch.delitem(sys.modules, name)
    extensions.load()
    yield
    extensions.load()


WAREHOUSE = """
[warehouse]
server = "sql"
cm_database = "CM"
authentication = "windows"
"""


def workspace(tmp_path: Path, platform: str = PLATFORM, warehouse: str = WAREHOUSE) -> Path:
    folder = tmp_path / "workspace"
    folder.mkdir()
    text = (FIXTURES / "settings.toml").read_text() + platform + warehouse
    (folder / "settings.toml").write_text(text)
    return folder


def from_the_cm_database(monkeypatch: pytest.MonkeyPatch) -> None:
    from cm_platform import baselines

    monkeypatch.setattr(baselines, "cm_records", lambda found, environ: RECORDS)


RECORDS: dict[str, list[dict[str, object]]] = {
    "system": [{"Name": "Fielded Platform"}, {"Name": "Development Lab"}],
    "version": [
        {"Name": "Fielded Platform Q4", "of": "Fielded Platform", "versionNumber": "Q4"},
        {"Name": "Fielded Platform Q4 OOB", "of": "Fielded Platform", "versionNumber": "Q4.1"},
        {"Name": "Lab 2026.1", "of": "Development Lab", "versionNumber": "2026.1"},
        {"Name": "Image 7.3", "of": "Image", "versionNumber": "7.3"},
        {"Name": "Agent 5.8", "of": "Agent", "versionNumber": "5.8"},
    ],
    "information": [{"Name": "Security Procedures Q4 rev A"}],
    "baseline": [
        {
            "Name": "Fielded Q4",
            "baselineType": "Product",
            "product": "Fielded Platform",
            "version": "Fielded Platform Q4",
            "status": "Approved",
            "componentInstances": ["Image 7.3", "Agent 5.8"],
            "documents": ["Security Procedures Q4 rev A"],
            "boardDecision": "ECP 0001 concurrence",
        },
        {
            "Name": "Fielded Q4 OOB",
            "baselineType": "Product",
            "product": "Fielded Platform",
            "version": "Fielded Platform Q4 OOB",
            "status": "Proposed",
            "supersedes": "Fielded Q4",
            "componentInstances": ["Image 7.3"],
        },
        {
            "Name": "Lab 2026.1",
            "baselineType": "Product",
            "product": "Development Lab",
            "version": "Lab 2026.1",
            "status": "Approved",
            "componentInstances": ["Agent 5.8"],
        },
        {
            "Name": "Product 6.0",
            "baselineType": "Product",
            "product": "Other",
            "status": "Approved",
        },
    ],
}


def test_the_package_adds_the_platform_module_to_cm() -> None:
    text = " ".join(cli._parser().format_help().split())
    assert "cm platform list" in text and "cm platform show" in text
    assert "(cm-kit-platform0.2.0)" in text.replace(" ", "")


def test_the_app_section_names_each_kind_s_system_and_the_authorities(tmp_path: Path) -> None:
    folder = workspace(tmp_path)
    found = settings.load_joined(folder, lambda project, name, branch: None, None)
    assert found.packages["platform"]["fielded_system"] == "Fielded Platform"


@pytest.mark.parametrize(
    ("section", "fault"),
    [
        (
            '\n[platform]\nfielded_system = "Same"\nlab_system = "Same"\nccb = "C"\n'
            'chief_engineer = "E"\nissm = "M"\nisso = "O"\n',
            "platform.fielded_system and platform.lab_system name one System",
        ),
        (
            '\n[platform]\nfielded_system = "F"\nlab_system = "L"\nccb = "C"\n'
            'chief_engineer = "E"\nissm = "M"\n',
            "platform.isso is missing",
        ),
    ],
)
def test_the_app_section_refuses_one_system_for_both_kinds_and_a_missing_authority(
    tmp_path: Path, section: str, fault: str
) -> None:
    folder = workspace(tmp_path, section)
    with pytest.raises(settings.BadSettingsFile, match=f"^Settings file: {fault}$"):
        settings.load_joined(folder, lambda project, name, branch: None, None)


def test_the_repository_section_is_retired_and_read_past_with_the_module_installed() -> None:
    assert settings.repository_placement("Platform", {"platform": {"data_folder": "cmdb"}}) == []
    assert settings.retired_sections({"platform": {"data_folder": "/cmdb"}}) == ["platform"]


def test_list_gives_each_platform_baseline_with_its_kind_and_leaves_out_other_products(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    folder = workspace(tmp_path)
    from_the_cm_database(monkeypatch)
    assert cli.main(["--workspace", str(folder), "platform", "list"]) == 0
    out = capsys.readouterr().out
    assert "Fielded Q4 | fielded | quarterly | approved | Fielded Platform Q4" in out
    assert "Fielded Q4 OOB | fielded | out-of-band | proposed | Fielded Platform Q4 OOB" in out
    assert "Lab 2026.1 | lab | quarterly | approved | Lab 2026.1" in out
    assert "Product 6.0" not in out


def test_list_takes_a_kind_and_json(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    folder = workspace(tmp_path)
    from_the_cm_database(monkeypatch)
    run = ["--workspace", str(folder), "--json", "platform", "list"]
    assert cli.main([*run, "--kind", "lab"]) == 0
    rows = json.loads(capsys.readouterr().out)
    assert [r["name"] for r in rows] == ["Lab 2026.1"]


def test_show_gives_the_kind_members_procedures_and_approval(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    folder = workspace(tmp_path)
    from_the_cm_database(monkeypatch)
    assert cli.main(["--workspace", str(folder), "platform", "show", "Fielded Q4"]) == 0
    out = capsys.readouterr().out
    assert "Kind: fielded, quarterly" in out
    assert "Install procedures: Security Procedures Q4 rev A" in out
    assert "Image 7.3 | Image | 7.3" in out
    assert "Approval: ECP 0001 concurrence" in out


def test_show_refuses_a_baseline_of_no_platform_kind(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    folder = workspace(tmp_path)
    from_the_cm_database(monkeypatch)
    assert cli.main(["--workspace", str(folder), "platform", "show", "Product 6.0"]) == 2
    assert "Product 6.0 is no platform baseline" in capsys.readouterr().err


def test_list_with_no_warehouse_section_exits_2_naming_it(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = workspace(tmp_path, warehouse="")
    assert cli.main(["--workspace", str(folder), "platform", "list"]) == 2
    assert "warehouse.server" in capsys.readouterr().err


def test_list_takes_no_folder_of_records(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = workspace(tmp_path)
    with pytest.raises(SystemExit) as stopped:
        cli.main(["--workspace", str(folder), "platform", "list", "--from", str(tmp_path)])
    assert stopped.value.code == 2


def test_records_from_gives_each_baseline_with_its_members_and_documents() -> None:
    from cm_platform import baselines

    rows = [
        {
            "name": "Fielded Q4",
            "product": "Fielded Platform",
            "status": "Approved",
            "version": "Fielded Platform Q4",
            "supersedes": None,
            "board_decision": "ECP 0001",
        },
    ]
    links = {
        "componentInstances": [("Fielded Q4", "Image 7.3"), ("Fielded Q4", "Agent 5.8")],
        "documents": [("Fielded Q4", "Security Procedures Q4 rev A")],
    }
    found = baselines.records_from(rows, links)
    assert found == [
        {
            "Name": "Fielded Q4",
            "product": "Fielded Platform",
            "status": "Approved",
            "version": "Fielded Platform Q4",
            "supersedes": "",
            "boardDecision": "ECP 0001",
            "componentInstances": ["Image 7.3", "Agent 5.8"],
            "documents": ["Security Procedures Q4 rev A"],
        }
    ]


def test_each_cm_command_on_the_module_s_pages_is_one_cm_has_with_the_module() -> None:
    parser = cli._parser()
    unknown: list[str] = []
    fence = re.compile(r"^\s*```(\w*)\s*$")
    for page in sorted((PACKAGE_ROOT / "docs").rglob("*.md")):
        language = None
        for line in page.read_text().splitlines():
            found = fence.match(line)
            if found:
                language = None if language is not None else found.group(1)
                continue
            if language not in ("powershell", "bash") or not line.strip().startswith("cm "):
                continue
            command = re.split(r"\s[|>]\s", line.strip())[0]
            argv = [re.sub(r"<[^>]+>", "1", word) for word in command.split()[1:]]
            try:
                parser.parse_args(argv)
            except SystemExit as stop:
                if stop.code not in (0, None):
                    unknown.append(f"{page.name}: {line.strip()}")
    assert unknown == []


@pytest.mark.integration
def test_list_and_show_read_the_baselines_of_the_test_area_s_cm_database(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    import os

    area = os.environ.get("CM_TEST_WORKSPACE")
    if not area:
        pytest.fail("CM_TEST_WORKSPACE is not set; it names the test area's workspace folder")
    lines = (Path(area) / "settings.toml").read_text().splitlines()
    start = lines.index("[warehouse]")
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("[")), len(lines))
    warehouse = "\n" + "\n".join(lines[start:end]) + "\n"
    platform = PLATFORM.replace("Fielded Platform", "PLN").replace("Development Lab", "Proto")
    folder = workspace(tmp_path, platform, warehouse)
    assert cli.main(["--workspace", str(folder), "platform", "list"]) == 0
    out = capsys.readouterr().out
    assert "PLN 5.0.5 Product Baseline | fielded | quarterly | approved | PLN 5.0.5" in out
    assert "Proto 8.1.0 Product Baseline | lab | quarterly | approved" in out
    show = ["--workspace", str(folder), "platform", "show", "PLN 5.0.5 Product Baseline"]
    assert cli.main(show) == 0
    out = capsys.readouterr().out
    assert "Workflow Control 5.0.5 build 1201 | Workflow Control | 5.0.5" in out
    assert "Approval: SYS-CCB 2026-02-20 PLN 5.0.5 Product Baseline" in out


def test_no_page_names_a_folder_of_platform_records() -> None:
    pages = [*sorted((PACKAGE_ROOT / "docs").rglob("*.md"))]
    pages += [PACKAGE_ROOT.parent / "docs" / "Reference" / "Placeholders.md"]
    named = [page.name for page in pages if "<platform-records-folder>" in page.read_text()]
    assert named == []
