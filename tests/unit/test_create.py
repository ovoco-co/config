from pathlib import Path

import pytest

from cmkit import settings as settings_module
from cmkit.intake import convert, create
from cmkit.record import store
from tests.fakes import FakeReader

EXPORT = Path(__file__).parent.parent / "fixtures" / "export"
WORKSPACE = (
    '[workspace]\nname = "Demo"\nnetwork = "north"\n'
    '[work_tracking]\ncollection = "http://server/DefaultCollection"\nproject = "Example-Project"\n'
    '[intake]\nexport_type = "Change Request (CR)"\nnumber_field = "Change Number"\n'
    'reference_field = "Requirement Reference"\n'
    '[intake.fields]\n"Change Number" = "Custom.Number"\n"Change Type" = "Custom.Kind"\n'
    '"Review Priority" = "Custom.Priority"\n"Site Found" = "Custom.Site"\n'
    '[code]\nrepository = "Example-Project"\nintegration_branch = "DevMaster"\n'
)


def workspace(folder: Path, text: str = WORKSPACE) -> settings_module.Settings:
    (folder / "settings.toml").write_text(text)
    store.create(folder)
    s = settings_module.load(folder)
    convert.run(s, EXPORT, folder, dry_run=False)
    return s


def feature_ids(folder: Path) -> dict[str, int | None]:
    with store.connect(folder) as db:
        return dict(db.execute("select number, feature_id from change_request order by number"))


def test_plan_records_found_ids_and_a_dry_run_sends_no_create(tmp_path: Path) -> None:
    s = workspace(tmp_path)
    reader = FakeReader()
    reader.seed_feature(900, {"Custom.Number": "TST-0002", "System.Title": "TST-0002 old"})
    rep = create.run(s, reader, tmp_path, dry_run=True)
    assert [(r.number, r.outcome, r.feature_id) for r in rep.rows] == [
        ("TST-0001", "to create", None),
        ("TST-0002", "found", 900),
    ]
    assert reader.created == [] and reader.branches == {}
    assert feature_ids(tmp_path) == {"TST-0001": None, "TST-0002": None}


def test_the_features_title_and_fields_come_from_the_map_and_an_absent_field_is_listed(
    tmp_path: Path,
) -> None:
    s = workspace(tmp_path)
    reader = FakeReader()
    rep = create.run(s, reader, tmp_path, dry_run=False)
    assert reader.created[0]["type"] == "Feature"
    assert reader.created[0]["fields"] == {
        "System.Title": "TST-0001 Add a column for the planning window",
        "Custom.Number": "TST-0001",
        "Custom.Kind": "ER",
        "Custom.Priority": "2",
    }
    row = rep.rows[0]
    assert row.outcome == "created" and row.feature_id == reader.created[0]["id"]
    assert row.absent_fields == ["Site Found"]
    assert feature_ids(tmp_path)["TST-0001"] == reader.created[0]["id"]


def test_branch_named_by_the_id_off_the_integration_branch_linked_and_found_when_it_exists(
    tmp_path: Path,
) -> None:
    s = workspace(tmp_path)
    reader = FakeReader()
    rep = create.run(s, reader, tmp_path, dry_run=False)
    first = reader.created[0]["id"]
    assert reader.branches[str(first)] == reader.ref_commit
    assert reader.relations[first] == [
        ("ArtifactLink", f"vstfs:///Git/Ref/proj-id%2Frepo-id%2FGB{first}", "Branch")
    ]
    assert rep.rows[0].branch == "created"
    rep = create.run(s, reader, tmp_path, dry_run=False)
    assert [(r.outcome, r.branch) for r in rep.rows] == [("found", "found"), ("found", "found")]
    assert len(reader.created) == 2


def test_a_refusal_is_recorded_and_the_run_continues(tmp_path: Path) -> None:
    s = workspace(tmp_path)
    reader = FakeReader()
    reader.refuse_numbers = {"TST-0001": "TF401320: Rule Error for field Custom.Kind"}
    rep = create.run(s, reader, tmp_path, dry_run=False)
    assert rep.rows[0].outcome == "refused" and "TF401320" in rep.rows[0].reason
    assert rep.rows[1].outcome == "created"
    assert feature_ids(tmp_path)["TST-0001"] is None
    assert rep.refused()


def test_a_missing_integration_branch_stops_before_any_create(tmp_path: Path) -> None:
    s = workspace(tmp_path)
    reader = FakeReader()
    reader.ref_commit = None
    try:
        create.run(s, reader, tmp_path, dry_run=False)
        raise AssertionError("expected NoBranch")
    except create.NoBranch as error:
        assert "DevMaster" in str(error) and "Example-Project" in str(error)
    assert reader.created == []


def test_no_repository_means_features_and_no_branches(tmp_path: Path) -> None:
    s = workspace(tmp_path, WORKSPACE.replace('repository = "Example-Project"\n', ""))
    reader = FakeReader()
    rep = create.run(s, reader, tmp_path, dry_run=False)
    assert [r.branch for r in rep.rows] == ["none", "none"]
    assert reader.branches == {}
    assert len(reader.created) == 2


def wrong(folder: Path, right: str, typed: str) -> settings_module.Settings:
    """Return the settings of a settings file with one server field typed another way."""
    assert right in WORKSPACE
    return workspace(folder, WORKSPACE.replace(right, typed))


@pytest.mark.parametrize("dry_run", [True, False])
def test_a_reference_name_the_type_lacks_is_refused_before_any_create_or_store_write(
    tmp_path: Path, dry_run: bool
) -> None:
    s = wrong(tmp_path, '"Change Type" = "Custom.Kind"', '"Change Type" = "Custom.Kindd"')
    reader = FakeReader()
    reader.seed_feature(900, {"Custom.Number": "TST-0002", "System.Title": "TST-0002 old"})
    with pytest.raises(create.WrongField) as refused:
        create.run(s, reader, tmp_path, dry_run=dry_run)
    assert str(refused.value) == (
        'Settings file intake.fields "Change Type" = "Custom.Kindd": '
        "the Feature type has no field with the reference name Custom.Kindd; "
        "cm record fields Feature lists the reference names"
    )
    assert reader.calls == ["type_fields"]
    assert reader.created == [] and reader.branches == {}
    assert feature_ids(tmp_path) == {"TST-0001": None, "TST-0002": None}


@pytest.mark.parametrize("dry_run", [True, False])
def test_a_display_name_on_the_number_field_is_refused_with_the_reference_name_to_type(
    tmp_path: Path, dry_run: bool
) -> None:
    s = wrong(tmp_path, '"Change Number" = "Custom.Number"', '"Change Number" = "CR Number"')
    reader = FakeReader()
    with pytest.raises(create.WrongField) as refused:
        create.run(s, reader, tmp_path, dry_run=dry_run)
    assert str(refused.value) == (
        'Settings file intake.fields "Change Number" = "CR Number": '
        "CR Number is the name the Feature form shows; type the reference name Custom.Number"
    )
    assert reader.calls == ["type_fields"] and reader.created == []


def test_a_display_name_is_matched_whatever_its_capitals(tmp_path: Path) -> None:
    s = wrong(tmp_path, '"Change Type" = "Custom.Kind"', '"Change Type" = "kind"')
    with pytest.raises(create.WrongField, match="type the reference name Custom.Kind$"):
        create.run(s, FakeReader(), tmp_path, dry_run=True)


def test_a_reference_name_with_other_capitals_is_refused_with_the_servers_spelling(
    tmp_path: Path,
) -> None:
    s = wrong(tmp_path, '"Change Type" = "Custom.Kind"', '"Change Type" = "custom.kind"')
    with pytest.raises(create.WrongField) as refused:
        create.run(s, FakeReader(), tmp_path, dry_run=True)
    assert str(refused.value) == (
        'Settings file intake.fields "Change Type" = "custom.kind": '
        "the server spells the reference name Custom.Kind"
    )


def test_each_wrong_line_is_named_on_a_line_of_its_own_in_the_settings_files_order(
    tmp_path: Path,
) -> None:
    typed = WORKSPACE.replace('"Change Number" = "Custom.Number"', '"Change Number" = "CR Number"')
    s = workspace(
        tmp_path, typed.replace('"Site Found" = "Custom.Site"', '"Site Found" = "Nowhere"')
    )
    with pytest.raises(create.WrongField) as refused:
        create.run(s, FakeReader(), tmp_path, dry_run=False)
    lines = str(refused.value).splitlines()
    assert len(lines) == 2
    assert lines[0].startswith('Settings file intake.fields "Change Number" = "CR Number": ')
    assert lines[1].startswith('Settings file intake.fields "Site Found" = "Nowhere": ')


def test_the_fields_are_read_from_the_type_the_settings_file_names(tmp_path: Path) -> None:
    s = workspace(tmp_path, WORKSPACE.replace("[intake]\n", '[intake]\nfeature_type = "Epic"\n'))
    reader = FakeReader()
    reader.kinds = ["Epic"]
    reader.fields = [("Number", "Custom.Number")]
    with pytest.raises(create.WrongField, match="the Epic type has no field"):
        create.run(s, reader, tmp_path, dry_run=True)


def test_right_reference_names_are_read_once_and_the_run_goes_on(tmp_path: Path) -> None:
    s = workspace(tmp_path)
    reader = FakeReader()
    rep = create.run(s, reader, tmp_path, dry_run=True)
    assert reader.calls[0] == "type_fields" and reader.calls.count("type_fields") == 1
    assert [r.outcome for r in rep.rows] == ["to create", "to create"]


def test_an_empty_store_is_reported_without_reading_the_server(tmp_path: Path) -> None:
    (tmp_path / "settings.toml").write_text(WORKSPACE.replace("Custom.Kind", "Custom.Kindd"))
    store.create(tmp_path)
    reader = FakeReader()
    rep = create.run(settings_module.load(tmp_path), reader, tmp_path, dry_run=True)
    assert rep.rows == [] and reader.calls == []


def test_a_change_request_with_no_category_is_skipped_and_named_while_the_mapping_is_set(
    tmp_path: Path,
) -> None:
    workspace(tmp_path)
    mapped = (
        WORKSPACE.replace(
            'reference_field = "Requirement Reference"\n',
            'reference_field = "Requirement Reference"\ncategory_field = "Change Type"\n',
        )
        + '[intake.categories]\n"ER" = "ER"\n'
    )
    (tmp_path / "settings.toml").write_text(mapped)
    s = settings_module.load(tmp_path)
    with store.connect(tmp_path) as db:
        db.execute("UPDATE change_request SET category = 'ER' WHERE number = 'TST-0001'")
        db.commit()
    reader = FakeReader()
    rep = create.run(s, reader, tmp_path, dry_run=False)
    outcomes = {r.number: (r.outcome, r.reason) for r in rep.rows}
    assert outcomes["TST-0002"] == ("skipped", "no category")
    assert outcomes["TST-0001"][0] == "created"
    assert rep.skipped() and "TST-0002: skipped (no category)" in create.text(rep)
    assert [c for c in reader.created if c["fields"].get("Custom.Number") == "TST-0002"] == []


def _export_with_description(folder: Path) -> Path:
    export = folder / "export"
    export.mkdir()
    (export / "TST-0003.md").write_text(
        "# [#CHGTEST-3] Show the window\n\n| Field | Value |\n|---|---|\n"
        "| Type | Change Request (CR) |\n| Change Number | TST-0003 |\n"
        "| Formal Number | TPS9305 |\n"
        "| Requirement Reference | SRS-0101 |\n\n## Description\n\nThe planner shall <show> it.\n\n"
        "## Status Summary\n"
    )
    (export / "TST-0004.md").write_text(
        "# [#CHGTEST-4] Sort the list\n\n| Field | Value |\n|---|---|\n"
        "| Type | Change Request (CR) |\n| Change Number | TST-0004 |\n"
        "| Requirement Reference | SRS-0102 |\n"
    )
    return export


def test_the_feature_has_the_exports_description_and_its_requirement_in_the_field(
    tmp_path: Path,
) -> None:
    text = WORKSPACE + '[atc]\nrequirement_field = "Custom.RequirementIDs"\nrequirements = "reqs"\n'
    (tmp_path / "settings.toml").write_text(text)
    store.create(tmp_path)
    s = settings_module.load(tmp_path)
    convert.run(s, _export_with_description(tmp_path), tmp_path, dry_run=False)
    reader = FakeReader()
    create.run(s, reader, tmp_path, dry_run=False)
    first, second = reader.created
    assert first["fields"]["System.Description"] == "<p>The planner shall &lt;show&gt; it.</p>"
    assert first["fields"]["Custom.RequirementIDs"] == "TPS9305"
    assert "System.Description" not in second["fields"]
    assert second["fields"]["Custom.RequirementIDs"] == "CHGTEST-4"


def test_the_requirement_file_column_finds_atcs_file_by_its_formal_number(tmp_path: Path) -> None:
    from cmkit.intake import listing

    text = WORKSPACE + '[atc]\nrequirements = "reqs"\n'
    (tmp_path / "settings.toml").write_text(text)
    store.create(tmp_path)
    s = settings_module.load(tmp_path)
    convert.run(s, _export_with_description(tmp_path), tmp_path, dry_run=False)
    (tmp_path / "reqs").mkdir()
    (tmp_path / "reqs" / "TPS9305.req.md").write_text("x")
    (tmp_path / "reqs" / "CHGTEST-4.req.md").write_text("x")
    by = {r["Number"]: r for r in listing.rows(s, tmp_path)}
    assert by["TST-0003"]["Requirement file"] == "found"
    assert by["TST-0004"]["Requirement file"] == "found"


SEVERAL = WORKSPACE.replace(
    '[code]\nrepository = "Example-Project"\nintegration_branch = "DevMaster"\n',
    '[code]\ndefault = "Example-Project"\n'
    '[code.repositories."Example-Project"]\nintegration_branch = "DevMaster"\n'
    '[code.repositories.Tools]\nintegration_branch = "trunk"\n',
)


def converted_for(folder: Path, repository: str) -> settings_module.Settings:
    (folder / "settings.toml").write_text(SEVERAL)
    store.create(folder)
    s = settings_module.load(folder)
    convert.run(s, EXPORT, folder, dry_run=False, repository=repository)
    return s


def test_a_conversion_keeps_the_repository_each_change_request_is_work_on(tmp_path: Path) -> None:
    converted_for(tmp_path, "tools")
    with store.connect(tmp_path) as db:
        kept = {r[0] for r in db.execute("select repository from change_request")}
    assert kept == {"Tools"}


def test_a_later_conversion_with_no_repository_keeps_the_one_recorded(tmp_path: Path) -> None:
    s = converted_for(tmp_path, "Tools")
    rep = convert.run(s, EXPORT, tmp_path, dry_run=False)
    assert rep.converted == []
    with store.connect(tmp_path) as db:
        assert {r[0] for r in db.execute("select repository from change_request")} == {"Tools"}


def test_a_conversion_for_a_repository_the_settings_file_lacks_is_refused(tmp_path: Path) -> None:
    import pytest

    (tmp_path / "settings.toml").write_text(SEVERAL)
    store.create(tmp_path)
    with pytest.raises(
        settings_module.SettingMissing, match="^Settings file names no repository Nope; "
    ):
        convert.run(settings_module.load(tmp_path), EXPORT, tmp_path, False, repository="Nope")


def test_create_makes_no_branch_in_another_repository_than_the_change_requests_own(
    tmp_path: Path,
) -> None:
    s = converted_for(tmp_path, "Tools")
    reader = FakeReader()
    rep = create.run(s, reader, tmp_path, dry_run=False)
    assert [(r.outcome, r.branch, r.reason) for r in rep.rows] == [
        ("created", "none", "its work is on Tools; run with --repository Tools"),
        ("created", "none", "its work is on Tools; run with --repository Tools"),
    ]
    assert reader.branches == {}
    reader.repositories["Tools"] = {}
    rep = create.run(s.as_code("Tools"), reader, tmp_path, dry_run=False)
    assert [(r.outcome, r.branch) for r in rep.rows] == [("found", "created"), ("found", "created")]
    assert len(reader.branches) == 2


def test_a_change_request_with_no_repository_recorded_is_branched_as_before(
    tmp_path: Path,
) -> None:
    s = workspace(tmp_path)
    rep = create.run(s, FakeReader(), tmp_path, dry_run=False)
    assert [r.branch for r in rep.rows] == ["created", "created"]


def test_a_conversion_from_inside_a_repositorys_clone_records_that_repository(
    tmp_path: Path,
) -> None:
    import shutil

    (tmp_path / "settings.toml").write_text(SEVERAL + 'clone = "clones/Tools"\n')
    store.create(tmp_path)
    s = settings_module.load(tmp_path)
    inside = tmp_path / "clones" / "Tools" / "docs" / "export"
    shutil.copytree(EXPORT, inside)
    convert.run(s, inside, tmp_path, dry_run=False)
    with store.connect(tmp_path) as db:
        assert {r[0] for r in db.execute("select repository from change_request")} == {"Tools"}


def test_a_conversion_from_outside_each_clone_records_no_repository(tmp_path: Path) -> None:
    (tmp_path / "settings.toml").write_text(SEVERAL + 'clone = "clones/Tools"\n')
    store.create(tmp_path)
    (tmp_path / "clones" / "Tools-old").mkdir(parents=True)
    convert.run(settings_module.load(tmp_path), EXPORT, tmp_path, dry_run=False)
    with store.connect(tmp_path) as db:
        assert {r[0] for r in db.execute("select repository from change_request")} == {""}
