"""Records a release's bill of materials from its media build on the server, then compares it."""

import os
import re
from pathlib import Path

import pytest

from cmkit import cli
from cmkit import settings as settings_module
from cmkit.ado import Client
from cmkit.release import sbom

pytestmark = pytest.mark.integration

TAG = "Release-2.1.0-FR-B2"
EARLIER = "Release-1.2"
FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "sbom"


def cm(folder: Path, *args: str) -> int:
    return cli.main(["--workspace", str(folder), *args])


@pytest.fixture(scope="module")
def workspace(tmp_path_factory: pytest.TempPathFactory) -> Path:
    folder = tmp_path_factory.mktemp("sbom")
    source = Path(os.environ["CM_TEST_WORKSPACE"]) / "settings.toml"
    text = re.sub(r"\n\[svd\]\n(?:[^\[\n][^\n]*\n|\n)*", "\n", source.read_text())
    (folder / "settings.toml").write_text(text)
    assert cm(folder, "record", "create") == 0
    assert cm(folder, "record", "load", "work-items") in (0, 1)
    assert cm(folder, "record", "load", "code") == 0
    assert cm(folder, "record", "load", "tags") in (0, 1)
    return folder


def media_of_build(settings: settings_module.Settings, into: Path) -> str:
    """Write the media artifact of the tag's newest completed build into the folder."""
    collection, project = settings.require_work_tracking()
    reader = Client(collection, os.environ[settings.token_variable])
    build = next(b for b in reader.tag_builds(project, TAG) if b.get("status") == "completed")
    artifact = next(
        a for a in reader.build_artifacts(project, int(build["id"])) if a["name"] == "media"
    )
    container = int(str(artifact["resource"]["data"]).split("/")[1])
    for item in reader.container_items(container, "media"):
        if item.get("itemType") == "file":
            path = into / str(item["path"]).removeprefix("media/")
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(reader.container_file(container, str(item["path"])))
    return f"build {build['buildNumber']} ({build['id']})"


def test_the_release_builds_bill_of_materials_records_and_matches_the_media(
    workspace: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    capsys.readouterr()
    assert cm(workspace, "release", "sbom", TAG) == 0
    out = capsys.readouterr().out
    assert re.search(r"Source: build \S+ \(\d+\), artifact sbom, _manifest/spdx_2.2/", out), out
    assert "Format: SPDX 2.2" in out
    kept = sbom.recorded(workspace, TAG)
    assert kept is not None
    named = {p.name: p for p in kept.bill.packages}
    assert named["Rehearsal Features"].described
    assert named["Rehearsal Features"].version == TAG
    assert (named["lodash"].version, named["dayjs"].version) == ("4.17.21", "1.11.10")
    media = workspace / "media"
    built = media_of_build(settings_module.load(workspace), media)
    assert built in kept.source
    assert not (media / "_manifest").exists()
    assert cm(workspace, "release", "media", TAG, str(media)) == 0
    capsys.readouterr()
    assert cm(workspace, "release", "sbom", TAG, "--media") == 0
    assert "Result: matches the media" in capsys.readouterr().out


def test_the_trial_file_records_and_the_comparisons_name_the_differences(
    workspace: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert cm(workspace, "release", "sbom", EARLIER, str(FIXTURE / "spdx-2.2.json")) == 0
    out = capsys.readouterr().out
    assert "Files: 15" in out and "Packages: 1" in out
    assert cm(workspace, "release", "sbom", EARLIER, str(FIXTURE / "cyclonedx.json")) == 2
    assert cm(workspace, "release", "sbom", EARLIER, str(FIXTURE / "spdx-2.1.json")) == 2
    capsys.readouterr()
    if sbom.recorded(workspace, TAG) is None:
        assert cm(workspace, "release", "sbom", TAG) == 0
    assert cm(workspace, "release", "sbom", TAG, "--compare", EARLIER) == 0
    rows = capsys.readouterr().out
    assert re.search(r"dayjs\s+added\s+1\.11\.10", rows), rows
    assert re.search(r"lodash\s+added\s+4\.17\.21", rows), rows
    values = Path(os.environ["CM_TEST_WORKSPACE"]) / "cmdb-exchange" / "release-values.csv"
    assert cm(workspace, "release", "values", str(values)) == 0
    capsys.readouterr()
    assert cm(workspace, "release", "sbom", TAG, "--check") == 1
    out = capsys.readouterr().out
    assert re.search(r"dayjs\s+not in the CMDB", out), out
    assert re.search(r"SQL Server\s+not in the bill of materials", out), out
    assert re.search(r"lodash\s+version differs\s+4\.17\.21\s+4\.17\.20, Transitive", out), out
    assert "Result: differs from the CMDB" in out
