from pathlib import Path

import pytest

from cmkit import branching, settings

BASE = '[workspace]\nname = "Demo"\nnetwork = "office"\n'

SCHEME = (
    BASE
    + '[code]\ndefault = "Tools"\n'
    + '\n[code.repositories.Tools]\nintegration_branch = "trunk"\n'
    + 'release_branches = ["release/*", "lts"]\nprotected_branches = ["main"]\n'
    + '\n[code.repositories.Docs]\nintegration_branch = "develop"\nrelease_branch = "main"\n'
    + '\n[code.repositories.History]\nintegration_branch = "line-a"\n'
    + '\n[branching]\nrelease_branches = ["test", "main"]\nprotected_branches = ["line-*"]\n'
    + 'work_item_in_branch = "-(?:fix|change)-([0-9]+)-"\n'
)


def _load(folder: Path, body: str) -> settings.Settings:
    (folder / "settings.toml").write_text(body)
    return settings.load(folder)


def test_a_branch_fits_a_name_or_the_text_before_a_star() -> None:
    assert branching.fits("release/*", "release/2.4") and branching.fits("lts", "lts")
    assert not branching.fits("release/*", "releases") and not branching.fits("lts", "lts2")
    assert not branching.fits("release/*", "Release/2.4")


def test_a_repositorys_own_lines_come_before_the_branching_sections(tmp_path: Path) -> None:
    s = _load(tmp_path, SCHEME)
    assert branching.of(s, "tools").release == ("release/*", "lts")
    assert branching.of(s, "Docs").release == ("main",)
    assert branching.of(s, "History").release == ("test", "main")


def test_the_protected_branches_are_the_listed_ones_then_the_release_branches(
    tmp_path: Path,
) -> None:
    s = _load(tmp_path, SCHEME)
    assert branching.of(s, "Tools").protected == ("main", "release/*", "lts")
    assert branching.of(s, "Docs").protected == ("line-*", "main")
    assert branching.of(s, "History").protected == ("line-*", "test", "main")


def test_a_settings_file_with_no_branching_lines_has_the_one_release_branch_or_none(
    tmp_path: Path,
) -> None:
    body = BASE + '[code]\nrepository = "Main"\nintegration_branch = "DevMaster"\n'
    plain = branching.of(_load(tmp_path, body), "Main")
    assert (plain.release, plain.protected, plain.work_item) == ((), (), "")
    one = branching.of(_load(tmp_path, body + 'release_branch = "main"\n'), "main")
    assert (one.release, one.protected) == (("main",), ("main",))
    assert branching.of(_load(tmp_path, body), "Nope").release == ()


def test_the_release_branches_are_the_known_branches_the_items_fit_in_the_items_order() -> None:
    scheme = branching.Scheme(("release/*", "lts", "old/*"), (), "")
    known = ["lts", "release/2.5", "trunk", "release/2.4", "releases"]
    assert scheme.release_branches(known) == ["release/2.4", "release/2.5", "lts"]
    assert scheme.unfitted(known) == ["old/*"]
    assert scheme.is_release("release/9.9") and not scheme.is_release("trunk")


def test_a_branchs_work_item_is_its_whole_name_or_the_part_the_pattern_finds() -> None:
    plain = branching.Scheme((), (), "")
    assert plain.work_item_of("1234") == 1234 and plain.work_item_of("feature/1234") is None
    named = branching.Scheme((), (), "-(?:fix|change)-([0-9]+)-")
    assert named.work_item_of("2.4-fix-8103-jdoe") == 8103
    assert named.work_item_of("1234") == 1234
    assert named.work_item_of("2.4-jdoe") is None


@pytest.mark.parametrize(
    ("lines", "message"),
    [
        (
            '[code.repositories.Tools]\nintegration_branch = "trunk"\n'
            'release_branch = "main"\nrelease_branches = ["release/*"]\n',
            "^Settings file code.repositories.Tools has release_branch and release_branches;"
            " keep one$",
        ),
        (
            '[code.repositories.Tools]\nintegration_branch = "trunk"\n'
            'release_branches = "release/*"\n',
            "^Settings file code.repositories.Tools.release_branches has to be a list of branch"
            " names$",
        ),
        (
            '[code.repositories.Tools]\nintegration_branch = "trunk"\n[branching]\n'
            'protected_branches = ["rel*ease"]\n',
            "^Settings file branching.protected_branches: rel\\*ease has a star that is not at"
            " its end$",
        ),
        (
            '[code.repositories.Tools]\nintegration_branch = "trunk"\n[branching]\n'
            'release_branches = ["*"]\n',
            "^Settings file branching.release_branches: \\* names each branch; give the start"
            " of the names$",
        ),
        (
            '[code.repositories.Tools]\nintegration_branch = "trunk"\n[branching]\n'
            'work_item_in_branch = "AR-[0-9]+"\n',
            "^Settings file branching.work_item_in_branch has to be a pattern with one pair of"
            " round brackets, around the work item's number$",
        ),
        (
            '[code.repositories.Tools]\nintegration_branch = "trunk"\n[branching]\n'
            'work_item_in_branch = "AR-([0-9]+"\n',
            "^Settings file branching.work_item_in_branch is no pattern the kit can read: ",
        ),
        (
            '[code.repositories.Tools]\nintegration_branch = "trunk"\n[branching]\nscheme = "x"\n',
            "^Settings file has no line branching.scheme$",
        ),
    ],
)
def test_a_branching_line_of_the_wrong_kind_is_refused_naming_it(
    tmp_path: Path, lines: str, message: str
) -> None:
    with pytest.raises(settings.BadSettingsFile, match=message):
        _load(tmp_path, BASE + lines)


def test_a_release_item_that_fits_the_integration_branch_does_not_make_it_a_release_branch(
    tmp_path: Path,
) -> None:
    body = SCHEME.replace('release_branches = ["test", "main"]', 'release_branches = ["line-*"]')
    scheme = branching.of(_load(tmp_path, body), "History")
    known = ["line-a", "line-b", "trunk"]
    assert scheme.release_branches(known) == ["line-b"]
    assert not scheme.is_release("line-a") and scheme.is_release("line-b")
    assert scheme.unfitted(["line-a"]) == ["line-*"]
    named = branching.of(
        _load(tmp_path, body.replace('["line-*"]', '["line-a", "lts"]')), "History"
    )
    assert named.release_branches(known) == ["lts"]
