"""An installed package adds its module to cm and its section to the repository file."""

import sys
from pathlib import Path

import pytest

from cmkit import __version__, cli, extensions, settings

MODULE = """
NAME = "{name}"
HELP = "a demonstration module"
CM_KIT = "{versions}"
{prelude}

def add_verbs(verbs):
    hello = verbs.add_parser("hello", help="say hello")
    hello.add_argument("--who", default="world")
    return {{"hello": lambda args: (0, f"hello {{args.who}}")}}


def check_demo(lines):
    folder = lines.get("folder", "")
    return [] if not folder.startswith("/") else ["demo.folder has to be relative to the top"]


SECTIONS = {{"demo": (("folder",), check_demo)}}


def check_app(lines):
    return [] if lines.get("kind") in ("fielded", "lab") else ["demo.kind has to be fielded or lab"]


APP_SECTIONS = {{"demo": (("kind",), check_app)}}
"""


def installed(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    name: str = "demo",
    versions: str = ">=0.1",
    prelude: str = "",
) -> None:
    """Put a package named cmdemo 1.2.0 on the path, with its entry point under cm.modules."""
    tmp_path.mkdir(parents=True, exist_ok=True)
    (tmp_path / "cmdemo.py").write_text(
        MODULE.format(name=name, versions=versions, prelude=prelude)
    )
    info = tmp_path / "cmdemo-1.2.0.dist-info"
    info.mkdir()
    (info / "METADATA").write_text("Metadata-Version: 2.1\nName: cmdemo\nVersion: 1.2.0\n")
    (info / "entry_points.txt").write_text("[cm.modules]\ndemo = cmdemo\n")
    monkeypatch.syspath_prepend(str(tmp_path))
    monkeypatch.delitem(sys.modules, "cmdemo", raising=False)


@pytest.fixture(autouse=True)
def fresh() -> object:
    yield
    extensions.load()


def test_an_installed_package_s_module_runs_like_the_kit_s_own(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    installed(tmp_path, monkeypatch)
    assert cli.main(["demo", "hello", "--who", "Pat"]) == 0
    assert capsys.readouterr().out.strip() == "hello Pat"


def test_the_help_lists_the_module_with_its_package_and_version(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    installed(tmp_path, monkeypatch)
    text = cli._parser().format_help()
    assert "cm demo hello" in text
    assert "a demonstration module (cmdemo 1.2.0)" in text


def test_a_package_outside_its_versions_is_left_out_and_named(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    installed(tmp_path, monkeypatch, versions="<0.1")
    assert "cm demo" not in cli._parser().format_help()
    err = capsys.readouterr().err
    assert (
        f"cmdemo 1.2.0 works with cm-kit <0.1; this is cm-kit {__version__}, "
        "so cm leaves out its module"
    ) in err
    with pytest.raises(SystemExit):
        cli.main(["demo", "hello"])


def test_a_range_written_wrongly_is_named_as_one_outside_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    installed(tmp_path, monkeypatch, versions="about 1")
    cli._parser()
    assert "cmdemo 1.2.0 works with cm-kit about 1;" in capsys.readouterr().err


def test_a_module_that_takes_a_name_of_the_kit_s_own_is_left_out(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    installed(tmp_path, monkeypatch, name="record")
    cli._parser()
    assert (
        "cmdemo names its module record, which is cm-kit's own; cm leaves it out"
        in capsys.readouterr().err
    )


def test_a_package_that_cannot_be_loaded_is_left_out_with_its_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    installed(tmp_path, monkeypatch, prelude="raise RuntimeError('broken on purpose')")
    cli._parser()
    assert "cmdemo could not be loaded: broken on purpose; cm leaves it out" in (
        capsys.readouterr().err
    )


def test_a_registered_section_is_accepted_and_checked_and_unknown_without_its_package(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    before = settings.repository_placement("Platform", {"demo": {"folder": "cmdb"}})
    assert before == [("demo.folder", "cm-repository.toml of Platform has no line demo.folder")]
    installed(tmp_path, monkeypatch)
    extensions.load()
    assert settings.repository_placement("Platform", {"demo": {"folder": "cmdb"}}) == []
    assert settings.repository_placement("Platform", {"demo": {"folder": "/abs"}}) == [
        ("demo", "cm-repository.toml of Platform: demo.folder has to be relative to the top")
    ]
    assert settings.repository_placement("Platform", {"demo": {"other": "x"}}) == [
        ("demo.other", "cm-repository.toml of Platform has no line demo.other")
    ]


@pytest.mark.usefixtures("kit_alone")
def test_with_no_package_the_help_lists_the_kit_s_modules_alone() -> None:
    extensions.load()
    assert extensions.LOADED == []
    assert cli.main(["record", "types"]) == 0


FIXTURES = Path(__file__).parent.parent / "fixtures" / "settings_joined"


def joined_with(tmp_path: Path, extra: str) -> Path:
    folder = tmp_path / "workspace"
    folder.mkdir(parents=True)
    (folder / "settings.toml").write_text((FIXTURES / "settings.toml").read_text() + extra)
    return folder


def test_a_registered_app_section_is_read_and_checked_and_unknown_without_its_package(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    folder = joined_with(tmp_path, '\n[demo]\nkind = "lab"\n')
    with pytest.raises(settings.BadSettingsFile, match="has no section demo"):
        settings.load_joined(folder, lambda project, name, branch: None, None)
    installed(tmp_path / "package", monkeypatch)
    extensions.load()
    found = settings.load_joined(folder, lambda project, name, branch: None, None)
    assert found.packages["demo"] == {"kind": "lab"}
    wrong = joined_with(tmp_path / "other", '\n[demo]\nkind = "both"\n')
    with pytest.raises(settings.BadSettingsFile, match=r"^Settings file: demo.kind has to be"):
        settings.load_joined(wrong, lambda project, name, branch: None, None)
