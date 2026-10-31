from pathlib import Path

import pytest

from cmkit import settings as settings_module
from cmkit.record import store
from cmkit.release import history, sbom
from tests.unit.status_store import FR, loaded

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "sbom"
TRIAL = FIXTURES / "spdx-2.2.json"
ADVISED = FIXTURES / "spdx-2.3-advisories.json"
TRIAL_HASH = "85fa51e35fb93101e8e5fbfae5d3600008cf0131ea2064dc03bfe4e2391be6b9"


@pytest.fixture
def ready(tmp_path: Path) -> settings_module.Settings:
    return loaded(tmp_path, tags=True)


# T001: read, refuse, record, and print


def test_the_sbom_tools_file_reads_its_hash_form_creators_package_and_files() -> None:
    bill = sbom.read(TRIAL.read_bytes())
    assert (bill.sha256, bill.form, bill.version) == (TRIAL_HASH, "SPDX", "2.2")
    assert bill.created == "2026-10-28T03:06:23Z"
    assert bill.creators == "Organization: Ovoco; Tool: Microsoft.SBOMTool-4.1.5"
    assert bill.packages == [
        sbom.Package(
            name="Rehearsal-Features",
            version="20261027.1",
            supplier="Ovoco",
            license="",
            purl="pkg:swid/Ovoco/ovoco.com/Rehearsal-Features@20261027.1"
            "?tag_id=f883c136-478a-44c6-b3a7-f65ba668ddaa",
            described=True,
        )
    ]
    assert len(bill.files) == 15
    assert (
        "cm-pipeline.yml",
        "b28b6f7250a2ddb982027765ff27267e37eb2241a68c5f3fcbaeba8f5ab83fc8",
    ) in bill.files
    assert bill.advisories == []


def test_a_package_reads_its_supplier_license_and_advisories_as_the_task_writes_them() -> None:
    bill = sbom.read(ADVISED.read_bytes())
    assert bill.version == "2.3"
    named = {p.name: p for p in bill.packages}
    assert named["Newtonsoft.Json"].supplier == "Newtonsoft"
    assert named["Newtonsoft.Json"].license == "MIT"
    assert named["System.Text.Json"].license == "MIT"
    assert (named["Serilog"].supplier, named["Serilog"].license) == ("", "")
    assert [p.name for p in bill.packages if p.described] == ["Example-Project"]
    assert bill.advisories == [
        sbom.Advisory(
            "Newtonsoft.Json",
            "12.0.1",
            "GHSA-5crp-9r3c-p9vr",
            "HIGH",
            "Improper Handling of Exceptional Conditions in Newtonsoft.Json",
        ),
        sbom.Advisory(
            "Serilog", "2.10.0", "GHSA-0000-0000-0000", "unknown", "An advisory with no severity"
        ),
    ]
    assert bill.files == [("bin/app.dll", "a" * 64), ("setup.msi", "c" * 64)]


@pytest.mark.parametrize(
    ("name", "text", "form"),
    [
        ("cyclonedx.json", None, "a CycloneDX file"),
        ("spdx-2.1.json", None, "SPDX-2.1"),
        ("text", b"not json at all", "not JSON"),
        ("other", b'{"name": "x"}', "JSON with no spdxVersion"),
        ("list", b"[1, 2]", "JSON with no spdxVersion"),
    ],
)
def test_a_file_of_another_form_is_refused_naming_the_form(
    name: str, text: bytes | None, form: str
) -> None:
    data = text if text is not None else (FIXTURES / name).read_bytes()
    with pytest.raises(sbom.Refused) as refused:
        sbom.read(data)
    assert form in str(refused.value)
    assert "SPDX 2.2 or 2.3 in JSON" in str(refused.value)


def test_the_record_replaces_the_tags_earlier_one_and_a_dry_run_writes_nothing(
    ready: settings_module.Settings, tmp_path: Path
) -> None:
    trial = sbom.read(TRIAL.read_bytes())
    sbom.record(tmp_path, FR, trial, str(TRIAL), "T1", dry_run=True)
    assert sbom.recorded(tmp_path, FR) is None
    sbom.record(tmp_path, FR, trial, str(TRIAL), "T1", dry_run=False)
    sbom.record(tmp_path, FR, sbom.read(ADVISED.read_bytes()), "advised.json", "T2", False)
    kept = sbom.recorded(tmp_path, FR)
    assert kept is not None
    assert (kept.source, kept.bill.version, kept.recorded_at) == ("advised.json", "2.3", "T2")
    assert [p.name for p in kept.bill.packages] == [
        "Example-Project",
        "Newtonsoft.Json",
        "Serilog",
        "System.Text.Json",
    ]
    assert len(kept.bill.files) == 2 and len(kept.bill.advisories) == 2
    with store.connect(tmp_path) as db:
        assert db.execute("SELECT COUNT(*) FROM release_sbom").fetchone() == (1,)


def test_a_tag_the_store_lacks_is_refused(ready: settings_module.Settings, tmp_path: Path) -> None:
    with pytest.raises(history.NoTag):
        sbom.record(tmp_path, "Release-9", sbom.read(TRIAL.read_bytes()), "f", "T1", False)


def test_the_command_records_the_file_and_prints_it_and_refuses_another_form_with_exit_2(
    ready: settings_module.Settings, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    from cmkit import cli

    argv = ["--workspace", str(tmp_path), "release", "sbom", FR, str(ADVISED)]
    assert cli.main([*argv, "--dry-run"]) == 0
    out = capsys.readouterr().out
    assert f"Bill of materials of {FR} to record" in out and "Dry run" in out
    assert sbom.recorded(tmp_path, FR) is None
    assert cli.main(argv) == 0
    out = capsys.readouterr().out
    assert f"Bill of materials of {FR} recorded" in out
    assert f"Source: {ADVISED}" in out
    assert "Format: SPDX 2.3" in out and "Created: 2026-10-30T12:00:00Z" in out
    assert "Newtonsoft.Json" in out and "GHSA-5crp-9r3c-p9vr" in out and "HIGH" in out
    assert "Advisories: 2" in out
    cyclone = str(FIXTURES / "cyclonedx.json")
    assert cli.main(["--workspace", str(tmp_path), "release", "sbom", FR, cyclone]) == 2
    assert "a CycloneDX file" in capsys.readouterr().err


# T002: the release build's file


MANIFEST = "_manifest/spdx_2.2/manifest.spdx.json"


class Builds:
    """A stand-in for the server's builds, their artifacts, and their files."""

    def __init__(self, builds: list[dict[str, object]], kept: dict[int, bytes]) -> None:
        self.builds = builds
        self.kept = kept
        self.read: list[int] = []

    def tag_builds(self, project: str, tag: str) -> list[dict[str, object]]:
        return self.builds

    def build_artifacts(self, project: str, build: int) -> list[dict[str, object]]:
        self.read.append(build)
        return [
            {"name": "logs", "resource": {"type": "FilePath", "data": "\\\\share\\logs"}},
            {"name": "drop", "resource": {"type": "Container", "data": f"#/{build + 100}/drop"}},
        ]

    def container_items(self, container: int, path: str) -> list[dict[str, object]]:
        build = container - 100
        found: list[dict[str, object]] = [{"path": f"{path}/setup.msi", "itemType": "file"}]
        if build in self.kept:
            found.append({"path": f"{path}/{MANIFEST}", "itemType": "file"})
        return found

    def container_file(self, container: int, path: str) -> bytes:
        assert path == f"drop/{MANIFEST}"
        return self.kept[container - 100]


def build(number: int, status: str = "completed") -> dict[str, object]:
    return {"id": number, "buildNumber": f"2026103{number}.1", "status": status}


def test_the_newest_completed_build_of_the_tag_that_kept_the_file_is_read() -> None:
    reader = Builds([build(4, "inProgress"), build(3), build(2), build(1)], {2: b"two", 1: b"one"})
    data, source = sbom.from_build(reader, "Example-Project", FR)
    assert data == b"two"
    assert source == f"build 20261032.1 (2), artifact drop, {MANIFEST}"
    assert reader.read == [3, 2]


def test_a_tag_with_no_build_or_no_build_that_kept_the_file_is_refused() -> None:
    with pytest.raises(sbom.Refused) as none:
        sbom.from_build(Builds([], {}), "Example-Project", FR)
    assert str(none.value) == f"No build of {FR} in Example-Project"
    with pytest.raises(sbom.Refused) as kept:
        sbom.from_build(Builds([build(3), build(2, "inProgress")], {}), "Example-Project", FR)
    assert str(kept.value) == (
        f"No completed build of {FR} kept {MANIFEST}; read build 20261033.1 (3)"
    )


def test_the_command_with_no_file_records_the_release_builds_file_and_names_the_build(
    ready: settings_module.Settings,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from cmkit import cli
    from cmkit.release import command

    argv = ["--workspace", str(tmp_path), "release", "sbom", FR]
    monkeypatch.delenv("CM_TOKEN", raising=False)
    assert cli.main(argv) == 2
    assert "Environment variable CM_TOKEN is not set" in capsys.readouterr().err
    monkeypatch.setenv("CM_TOKEN", "secret-token")
    reader = Builds([build(3)], {3: TRIAL.read_bytes()})
    made: list[tuple[str, str]] = []

    def client(collection: str, token: str) -> Builds:
        made.append((collection, token))
        return reader

    monkeypatch.setattr(command, "Client", client)
    assert cli.main(argv) == 0
    out = capsys.readouterr().out
    assert made == [("http://server/DefaultCollection", "secret-token")]
    assert f"Source: build 20261033.1 (3), artifact drop, {MANIFEST}" in out
    kept = sbom.recorded(tmp_path, FR)
    assert kept is not None and kept.bill.sha256 == TRIAL_HASH
    monkeypatch.setattr(command, "Client", lambda collection, token: Builds([], {}))
    assert cli.main(argv) == 2
    assert f"No build of {FR} in Example-Project" in capsys.readouterr().err


# T003: compare, check, and media


def package(name: str, version: str, described: bool = False) -> sbom.Package:
    return sbom.Package(name, version, "", "", "", described)


def test_the_comparison_lists_packages_added_removed_and_changed_leaving_the_release_out() -> None:
    earlier = [
        package("Example-Project", "1", described=True),
        package("Serilog", "2.10.0"),
        package("newtonsoft.json", "12.0.1"),
        package("Polly", "7.0.0"),
    ]
    later = [
        package("Example-Project", "2", described=True),
        package("Newtonsoft.Json", "13.0.3"),
        package("Polly", "7.0.0"),
        package("Dapper", "2.1.0"),
    ]
    assert sbom.compare(earlier, later) == [
        {"Package": "Dapper", "Change": "added", "Version": "2.1.0", "Earlier version": ""},
        {
            "Package": "Newtonsoft.Json",
            "Change": "changed",
            "Version": "13.0.3",
            "Earlier version": "12.0.1",
        },
        {"Package": "Serilog", "Change": "removed", "Version": "", "Earlier version": "2.10.0"},
    ]


def test_the_check_names_a_package_the_cmdb_lacks_a_product_the_bill_lacks_and_a_version() -> None:
    packages = [
        package("Example-Project", "1", described=True),
        package("route builder", "6.0.0"),
        package("Newtonsoft.Json", "13.0.3"),
        package("Serilog", "2.10.0"),
        package("Dapper", "2.1.0"),
    ]
    values_rows = [
        ("component", "Route Builder", "", ""),
        ("supplied", "Newtonsoft.Json", "12.0.1", "COTS"),
        ("supplied", "Dapper", "2.1.0", "Transitive"),
        ("supplied", "Map Server", "11.2", "GOTS"),
        ("supplied", "Weather Feed", "3.0", "Co-Contractor"),
    ]
    assert sbom.check(packages, values_rows) == [
        {
            "Name": "Map Server",
            "Finding": "not in the bill of materials",
            "Bill of materials": "",
            "CMDB": "11.2, GOTS",
        },
        {
            "Name": "Newtonsoft.Json",
            "Finding": "version differs",
            "Bill of materials": "13.0.3",
            "CMDB": "12.0.1, COTS",
        },
        {
            "Name": "Serilog",
            "Finding": "not in the CMDB",
            "Bill of materials": "2.10.0",
            "CMDB": "",
        },
    ]


def test_the_media_comparison_names_a_file_on_one_side_and_a_hash_that_differs() -> None:
    files = [("bin/app.dll", "a" * 64), ("setup.msi", "c" * 64), ("readme.txt", "d" * 64)]
    media = [("setup.msi", "c" * 64), ("bin/app.dll", "e" * 64), ("disc.iso", "f" * 64)]
    assert sbom.against_media(files, media) == [
        {
            "File": "bin/app.dll",
            "Finding": "hash differs",
            "Bill of materials": "a" * 64,
            "Media": "e" * 64,
        },
        {
            "File": "disc.iso",
            "Finding": "only in the media",
            "Bill of materials": "",
            "Media": "f" * 64,
        },
        {
            "File": "readme.txt",
            "Finding": "only in the bill of materials",
            "Bill of materials": "d" * 64,
            "Media": "",
        },
    ]


def test_the_commands_compare_check_and_media_read_the_records_and_exit_1_on_a_difference(
    ready: settings_module.Settings, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    from cmkit import cli
    from cmkit.release import shipping, values
    from tests.unit.status_store import ER

    base = ["--workspace", str(tmp_path), "release", "sbom"]
    assert cli.main([*base, FR, "--check"]) == 2
    assert f"No bill of materials is recorded for {FR}; run cm release sbom" in (
        capsys.readouterr().err
    )
    sbom.record(tmp_path, ER, sbom.read(TRIAL.read_bytes()), "trial", "T1", False)
    sbom.record(tmp_path, FR, sbom.read(ADVISED.read_bytes()), "advised", "T2", False)
    assert cli.main([*base, FR, "--compare", ER]) == 0
    out = capsys.readouterr().out
    assert f"Bill of materials of {FR} against {ER}" in out
    assert "Newtonsoft.Json" in out and "added" in out
    assert cli.main([*base, FR, "--check"]) == 2
    assert f"No release values are loaded for {FR}; run cm release values" in (
        capsys.readouterr().err
    )
    sheet = tmp_path / "release-values.csv"
    sheet.write_text(
        "Tag,Part,Name,Value,Detail,Record\n"
        f"{FR},supplied,Newtonsoft.Json,12.0.1,COTS,Version.inVersion\n"
        f"{FR},supplied,Serilog,2.10.0,Transitive,Version.inVersion\n"
        f"{FR},supplied,System.Text.Json,8.0.4,Transitive,Version.inVersion\n"
    )
    assert values.load(ready, tmp_path, sheet, "T3", False).written
    assert cli.main([*base, FR, "--check"]) == 0
    assert "Result: matches the CMDB" in capsys.readouterr().out
    sheet.write_text(sheet.read_text() + f"{FR},supplied,Map Server,11.2,GOTS,Version.inVersion\n")
    values.load(ready, tmp_path, sheet, "T4", False)
    assert cli.main([*base, FR, "--check"]) == 1
    out = capsys.readouterr().out
    assert "Map Server" in out and "not in the bill of materials" in out
    assert "Result: differs from the CMDB" in out
    assert cli.main([*base, FR, "--media"]) == 2
    assert f"No media is recorded for {FR}; run cm release media" in capsys.readouterr().err
    (tmp_path / "media" / "bin").mkdir(parents=True)
    (tmp_path / "media" / "bin" / "app.dll").write_text("built\n")
    shipping.record_media(ready, tmp_path, FR, tmp_path / "media", "T5", False)
    assert cli.main([*base, FR, "--media"]) == 1
    out = capsys.readouterr().out
    assert "hash differs" in out and "only in the bill of materials" in out
    assert "Result: differs from the media" in out
    assert cli.main([*base, FR, str(TRIAL), "--check"]) == 2
    assert "Give a file to record, or one of --compare, --check, and --media" in (
        capsys.readouterr().err
    )


# T004: the release's status and its SVD


def test_the_status_names_the_bill_of_materials_and_the_row_never_blocks(
    ready: settings_module.Settings, tmp_path: Path
) -> None:
    from cmkit.release import shipping

    def row() -> dict[str, object]:
        rows = shipping.status(ready, tmp_path, FR)
        return next(r for r in rows if r["Check"] == "Bill of materials")

    assert row() == {"Check": "Bill of materials", "State": "not recorded", "Detail": ""}
    sbom.record(tmp_path, FR, sbom.read(ADVISED.read_bytes()), "advised.json", "T1", False)
    kept = sbom.recorded(tmp_path, FR)
    assert kept is not None
    assert row() == {
        "Check": "Bill of materials",
        "State": "recorded",
        "Detail": f"advised.json, SHA-256 {kept.bill.sha256}, 4 packages, 2 advisories",
    }
    assert not shipping.blocked([{"Check": "Bill of materials", "State": "not recorded"}])


def test_the_svd_lists_the_bill_of_materials_in_3_1_where_one_is_recorded(
    ready: settings_module.Settings, tmp_path: Path
) -> None:
    from cmkit.release import svd
    from tests.unit.test_svd import inputs

    assert "bill of materials" not in svd.markdown(inputs()).lower()
    named = svd.markdown(inputs(sbom=("manifest.spdx.json", "SPDX 2.2", TRIAL_HASH)))
    part = named.split("### 3.1")[1].split("### 3.2")[0]
    assert "| Software bill of materials | Format | SHA-256 |" in part
    assert f"| manifest.spdx.json | SPDX 2.2 | {TRIAL_HASH} |" in part
    assert svd.bill_of(tmp_path, FR) is None
    source = f"build 20261033.1 (3), artifact drop, {MANIFEST}"
    sbom.record(tmp_path, FR, sbom.read(TRIAL.read_bytes()), source, "T1", False)
    assert svd.bill_of(tmp_path, FR) == ("manifest.spdx.json", "SPDX 2.2", TRIAL_HASH)
