from pathlib import Path

import pytest

from cmkit import settings as settings_module
from cmkit.record import store
from cmkit.release import svd, values
from tests.unit.status_store import ER, FR, loaded

SHEET = (
    "Tag,Part,Name,Value,Detail,Record\n"
    f"{FR},field,DocNumber,EXT0000599,,Information.documentNumber\n"
    f"{FR},field,DocDate,2026-09-27,,Information.publishDate\n"
    f"{FR},component,Route Builder,,,Baseline.components\n"
    f"{FR},document,EXD0000030Q,A,SRS: Software Requirements Specification,Information.revision\n"
    f"{ER},field,Version,1.0.0,,Version.versionNumber\n"
)


@pytest.fixture
def ready(tmp_path: Path) -> settings_module.Settings:
    return loaded(tmp_path, tags=True)


def written(folder: Path, text: str) -> Path:
    path = folder / "release-values.csv"
    path.write_text(text)
    return path


# T001: the release values load


def test_the_sheet_loads_each_tags_rows_in_place_of_the_stores(
    ready: settings_module.Settings, tmp_path: Path
) -> None:
    dry = values.load(ready, tmp_path, written(tmp_path, SHEET), "T1", dry_run=True)
    assert (dry.read, dry.kept, dry.written) == (5, 5, False)
    made = values.load(ready, tmp_path, written(tmp_path, SHEET), "T1", dry_run=False)
    assert made.written and made.by_tag == {FR: 4, ER: 1}
    later = SHEET.replace("EXT0000599", "EXT0000600").replace(
        f"{ER},field,Version,1.0.0,,Version.versionNumber\n", ""
    )
    values.load(ready, tmp_path, written(tmp_path, later), "T2", dry_run=False)
    with store.connect(tmp_path) as db:
        rows = db.execute(
            "SELECT tag, part, name, value FROM release_value ORDER BY tag, part, name"
        ).fetchall()
    assert (FR, "field", "DocNumber", "EXT0000600") in rows
    assert (ER, "field", "Version", "1.0.0") in rows


def test_a_row_with_no_tag_or_an_unknown_part_loads_nothing(
    ready: settings_module.Settings, tmp_path: Path
) -> None:
    bad = SHEET + ",field,DocNumber,X,,Information.documentNumber\n" + f"{FR},table,X,Y,,Z\n"
    made = values.load(ready, tmp_path, written(tmp_path, bad), "T1", dry_run=False)
    assert not made.written
    assert made.skipped == [
        (7, "no Tag"),
        (8, "Part table is not field, component, document, or supplied"),
    ]
    with store.connect(tmp_path) as db:
        assert db.execute("SELECT COUNT(*) FROM release_value").fetchone() == (0,)


# T003: the SVD's Markdown and what is absent


FIELDS = {
    "DocNumber": ("EXT0000599", "Information.documentNumber"),
    "DocDate": ("2026-09-27", "Information.publishDate"),
    "Version": ("6.0.0.2", "Version.versionNumber"),
    "DeliveryOrder": ("26F0001", "CDRL.deliveryOrder"),
    "CDRL": ("A00B", "CDRL.cdrlNumber"),
    "Contract": ("N00000-26G0001", "CDRL.contract"),
    "DiskDate": ("2026-09-27", "Release.diskDate"),
    "LUM_Version": ("6.0.0.1", "Version.versionNumber"),
    "SVD Rev": ("Initial", "Information.revision"),
}
TEXTS = {number: f"Text of {number}." for number in svd.FROM_FILES}


def inputs(**changed: object) -> svd.Inputs:
    made = svd.Inputs(
        tag="Release-8.0.0.2-FR-B1",
        fields=dict(FIELDS),
        components=["Route Builder"],
        documents=[("EXD0000030Q", "A", "SRS: Software Requirements Specification")],
        media=[("disc1.iso", 10, "ab" * 32)],
        changes=[{"Change": 216, "Change request": "CR-7", "Type": "Feature", "Title": "Route"}],
        declared_on="2026-09-27",
        problems=[
            svd.Problem(221, "Bug", "Wrong day", "Active", "", "Fix the day", "Use the menu")
        ],
        sections=dict(TEXTS),
        title="Software Version Description",
        system="PLN",
        markings="",
        prepared_for="The customer",
        prepared_by="The team, 1 Main St",
        distribution="Distribution D",
        required=["LUM_Version"],
        tailored_out=[],
    )
    for key, value in changed.items():
        setattr(made, key, value)
    return made


def test_an_svd_with_every_value_has_the_dids_sections_in_order() -> None:
    whole = inputs()
    assert svd.absent(whole) == []
    text = svd.markdown(whole)
    headings = [line for line in text.splitlines() if line.startswith("#")]
    assert headings == [
        "# Software Version Description",
        "## 1 Scope",
        "### 1.1 Identification",
        "### 1.2 System Overview",
        "### 1.3 Document Overview",
        "## 2 Referenced Documents",
        "## 3 Version Description",
        "### 3.1 Inventory Of Materials Released",
        "### 3.2 Inventory Of Software Contents",
        "### 3.3 Changes Installed",
        "### 3.4 Adaptation Data",
        "### 3.5 Related Documents",
        "### 3.6 Installation Instructions",
        "### 3.7 Possible Problems And Known Errors",
        "## 4 Notes",
    ]
    for shown in (
        "| Document number | EXT0000599 |",
        "| Revision | Initial |",
        "| CDRL item | A00B |",
        "| LUM_Version | 6.0.0.1 |",
        "| disc1.iso | 10 | " + "ab" * 32 + " |",
        "| 216 | CR-7 | Feature | Route |",
        "| EXD0000030Q | SRS: Software Requirements Specification | A |",
        "| 221 | Bug | Wrong day | Active | Fix the day | Use the menu |",
        "Text of 3.6.",
    ):
        assert shown in text, shown


def test_what_is_absent_is_named_with_the_record_or_the_file_that_would_give_it() -> None:
    fields = {k: v for k, v in FIELDS.items() if k not in ("DocNumber", "SVD Rev", "LUM_Version")}
    sections = {k: v for k, v in TEXTS.items() if k != "3.6"}
    problems = [svd.Problem(221, "Bug", "Wrong day", "Active", "", "Fix the day", "")]
    found = svd.absent(
        inputs(fields=fields, sections=sections, problems=problems, media=[], declared_on=None)
    )
    assert found == [
        "absent: DocNumber, from Information.documentNumber",
        "absent: SVD Rev, from Information.revision",
        "absent: LUM_Version, from Version.versionNumber",
        "absent: section 3.6 Installation Instructions, from the file"
        " 3.6 Installation Instructions.md",
        "absent: the media; record it with cm release media",
        "Release-8.0.0.2-FR-B1 has not declared its problems; run cm release problems",
    ]
    declared = svd.absent(inputs(problems=problems))
    assert declared == ["absent: the Workaround of problem 221"]


def test_a_paragraph_tailored_out_says_so_and_needs_no_text() -> None:
    sections = {k: v for k, v in TEXTS.items() if k != "3.4"}
    made = inputs(sections=sections, tailored_out=["3.4"])
    assert svd.absent(made) == []
    text = svd.markdown(made)
    assert "### 3.4 Adaptation Data\n\nThis paragraph has been tailored out." in text


# T004: the command


def test_the_command_writes_the_svd_from_the_store_and_the_section_files(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    from cmkit import cli
    from cmkit.release import baseline, shipping
    from tests.unit.status_store import WORKSPACE

    svd_lines = (
        '[svd]\nsections_folder = "svd-sections"\nsystem = "PLN"\n'
        'prepared_for = "The customer"\nprepared_by = "The team"\ndistribution = "D"\n'
    )
    s = loaded(tmp_path, tags=True, workspace=WORKSPACE + svd_lines)
    whole = "\n".join(
        f"{FR},field,{name},{value},,{record}" for name, (value, record) in FIELDS.items()
    )
    sheet_text = "Tag,Part,Name,Value,Detail,Record\n" + whole + "\n" + SHEET.split("\n", 3)[3]
    assert values.load(s, tmp_path, written(tmp_path, sheet_text), "T1", False).written
    folder = tmp_path / "svd-sections"
    folder.mkdir()
    for number in svd.FROM_FILES:
        (folder / svd.file_name(number)).write_text(f"Text of {number}.\n")
    (tmp_path / "media").mkdir()
    (tmp_path / "media" / "disc1.iso").write_text("image\n")
    shipping.record_media(s, tmp_path, FR, tmp_path / "media", "T2", False)
    made = baseline.declare(s, tmp_path, FR, "2026-10-12T10:00:00Z", False)
    with store.connect(tmp_path) as db:
        for problem in made.problems:
            db.executemany(
                "INSERT INTO work_item_field VALUES (?,?,?,?)",
                [
                    (problem.number, s.proposed_fix_field, "Fix it", 99),
                    (problem.number, s.workaround_field, "Avoid it", 99),
                ],
            )
        db.commit()
    argv = ["--workspace", str(tmp_path), "release", "svd", FR]
    assert cli.main(argv) == 0
    out = capsys.readouterr().out
    assert "DocNumber: EXT0000599, from Information.documentNumber" in out
    path = Path(out.strip().splitlines()[-1].removeprefix("Wrote "))
    assert path.name.startswith(f"svd-{FR}-") and path.suffix == ".md"
    text = path.read_text()
    assert "### 3.7 Possible Problems And Known Errors" in text and "Avoid it" in text
    (folder / svd.file_name("3.6")).unlink()
    assert cli.main(argv) == 1
    out = capsys.readouterr().out
    assert "absent: section 3.6 Installation Instructions" in out
    assert "No document written" in out


def test_the_fix_and_workaround_read_as_text_where_the_form_stored_markup() -> None:
    assert svd.text(
        "<div>Correct the <b>sort</b> in 2.1.</div><div>Then&nbsp;retest &amp; ship.</div>"
    ) == ("Correct the sort in 2.1. Then retest & ship.")
    assert svd.text("Plain words stay.") == "Plain words stay."


def test_a_word_that_starts_with_a_full_stop_keeps_the_space_in_front_of_it() -> None:
    assert svd.text("Install the .NET SDK, then build.") == "Install the .NET SDK, then build."
    assert svd.text("<div>Fix it <b>now</b> .</div>") == "Fix it now."
