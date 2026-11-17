import zipfile
from collections.abc import Callable
from importlib.metadata import Distribution, distributions
from pathlib import Path

from kitcore.wheels import CHANGED, MATCHES, MISSING, UNREADABLE, check, sha256


def _install(wheel: Path, site: Path) -> None:
    with zipfile.ZipFile(wheel) as archive:
        archive.extractall(site)


def _found(site: Path) -> list[Distribution]:
    return list(distributions(path=[str(site)]))


def test_an_installed_wheel_matches_its_copy(
    tmp_path: Path, make_wheel: Callable[..., Path]
) -> None:
    wheel = make_wheel(tmp_path / "wheels", "demo-kit", "1.0.0")
    make_wheel(tmp_path / "wheels", "demo-kit", "2.0.0")
    _install(wheel, tmp_path / "site")
    (finding,) = check(tmp_path / "wheels", _found(tmp_path / "site"))
    assert (finding.name, finding.version, finding.state) == ("demo-kit", "1.0.0", MATCHES)
    assert finding.wheel == wheel.name
    assert finding.sha256 == sha256(wheel)
    assert finding.changed == ()


def test_a_changed_file_is_reported(tmp_path: Path, make_wheel: Callable[..., Path]) -> None:
    wheel = make_wheel(tmp_path / "wheels", "demo-kit", "1.0.0")
    _install(wheel, tmp_path / "site")
    (tmp_path / "site" / "demo_kit" / "__init__.py").write_text("changed\n")
    (finding,) = check(tmp_path / "wheels", _found(tmp_path / "site"))
    assert finding.state == CHANGED
    assert finding.changed == ("demo_kit/__init__.py",)


def test_a_removed_file_is_reported(tmp_path: Path, make_wheel: Callable[..., Path]) -> None:
    wheel = make_wheel(tmp_path / "wheels", "demo-kit", "1.0.0")
    _install(wheel, tmp_path / "site")
    (tmp_path / "site" / "demo_kit" / "__init__.py").unlink()
    (finding,) = check(tmp_path / "wheels", _found(tmp_path / "site"))
    assert finding.state == CHANGED


def test_a_distribution_with_no_wheel_is_not_in_the_folder(
    tmp_path: Path, make_wheel: Callable[..., Path]
) -> None:
    wheel = make_wheel(tmp_path / "elsewhere", "other-kit", "1.0.0")
    make_wheel(tmp_path / "wheels", "other-kit", "2.0.0")
    _install(wheel, tmp_path / "site")
    (finding,) = check(tmp_path / "wheels", _found(tmp_path / "site"))
    assert (finding.state, finding.wheel, finding.sha256) == (MISSING, "", "")


def test_pip_and_setuptools_are_left_out(tmp_path: Path, make_wheel: Callable[..., Path]) -> None:
    for name in ("pip", "setuptools", "demo-kit"):
        _install(make_wheel(tmp_path / "wheels", name, "1.0.0"), tmp_path / "site")
    names = [f.name for f in check(tmp_path / "wheels", _found(tmp_path / "site"))]
    assert names == ["demo-kit"]


def test_a_name_is_matched_however_it_is_spelled(
    tmp_path: Path, make_wheel: Callable[..., Path]
) -> None:
    wheel = make_wheel(tmp_path / "wheels", "Demo_Kit", "1.0.0")
    renamed = wheel.with_name("demo_kit-1.0.0-py3-none-any.whl")
    wheel.rename(renamed)
    _install(renamed, tmp_path / "site")
    (tmp_path / "wheels" / "not-a-wheel.whl").write_text("")
    (finding,) = check(tmp_path / "wheels", _found(tmp_path / "site"))
    assert finding.state == MATCHES


def test_files_installed_outside_the_package_are_left_out(
    tmp_path: Path, make_wheel: Callable[..., Path]
) -> None:
    wheel = make_wheel(tmp_path / "wheels", "demo-kit", "1.0.0", data=True)
    _install(wheel, tmp_path / "site")
    (tmp_path / "site" / "demo_kit-1.0.0.data" / "scripts" / "tool").unlink()
    (finding,) = check(tmp_path / "wheels", _found(tmp_path / "site"))
    assert finding.state == MATCHES


def test_a_wheel_that_cannot_be_read_is_reported(
    tmp_path: Path, make_wheel: Callable[..., Path]
) -> None:
    wheel = make_wheel(tmp_path / "elsewhere", "demo-kit", "1.0.0")
    _install(wheel, tmp_path / "site")
    (tmp_path / "wheels").mkdir()
    (tmp_path / "wheels" / "demo_kit-1.0.0-py3-none-any.whl").write_bytes(b"half copied")
    (finding,) = check(tmp_path / "wheels", _found(tmp_path / "site"))
    assert finding.state == UNREADABLE


def test_a_wheel_with_no_record_is_reported(
    tmp_path: Path, make_wheel: Callable[..., Path]
) -> None:
    wheel = make_wheel(tmp_path / "elsewhere", "demo-kit", "1.0.0")
    _install(wheel, tmp_path / "site")
    (tmp_path / "wheels").mkdir()
    with zipfile.ZipFile(tmp_path / "wheels" / "demo_kit-1.0.0-py3-none-any.whl", "w") as archive:
        archive.writestr("demo_kit/__init__.py", "")
    (finding,) = check(tmp_path / "wheels", _found(tmp_path / "site"))
    assert finding.state == UNREADABLE
