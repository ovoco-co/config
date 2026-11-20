import zipfile
from pathlib import Path

from cmkit import wheel_cleanup


def _wheel(folder: Path, name: str, version: str, requires: tuple[str, ...] = ()) -> Path:
    path = folder / f"{name}-{version}-py3-none-any.whl"
    meta = f"Name: {name}\nVersion: {version}\n" + "".join(
        f"Requires-Dist: {r}\n" for r in requires
    )
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr(f"{name}-{version}.dist-info/METADATA", meta)
    return path


def _names(paths: list[Path]) -> list[str]:
    return sorted(p.name for p in paths)


def test_the_newest_wheel_of_each_package_is_kept_and_the_earlier_ones_are_listed(
    tmp_path: Path,
) -> None:
    _wheel(tmp_path, "cmdb_kit", "0.3.5")
    _wheel(tmp_path, "cmdb_kit", "0.10.0")
    _wheel(tmp_path, "pyopenssl", "26.4.0")
    plan = wheel_cleanup.plan(tmp_path, {})
    assert _names(plan.unused) == ["cmdb_kit-0.3.5-py3-none-any.whl"]
    kept = {p.name: reason for p, reason in plan.kept}
    assert kept["cmdb_kit-0.10.0-py3-none-any.whl"] == "newest"
    assert kept["pyopenssl-26.4.0-py3-none-any.whl"] == "newest"


def test_a_pinned_version_is_kept_with_the_kit_core_it_requires(tmp_path: Path) -> None:
    _wheel(tmp_path, "kit_core", "0.4.0")
    _wheel(tmp_path, "kit_core", "0.5.0")
    _wheel(tmp_path, "kit_core", "0.3.0")
    _wheel(tmp_path, "cm_kit", "0.12.5", ("python-tds", "kit-core==0.4.0"))
    _wheel(tmp_path, "cm_kit", "0.12.8", ("kit-core==0.4.0",))
    _wheel(tmp_path, "cm_kit", "0.13.0", ("kit-core==0.5.0",))
    plan = wheel_cleanup.plan(tmp_path, {"cm-kit": {"0.12.5": "pinned by proto-workspace"}})
    assert _names(plan.unused) == [
        "cm_kit-0.12.8-py3-none-any.whl",
        "kit_core-0.3.0-py3-none-any.whl",
    ]
    kept = {p.name: reason for p, reason in plan.kept}
    assert kept["cm_kit-0.12.5-py3-none-any.whl"] == "pinned by proto-workspace"
    assert kept["kit_core-0.4.0-py3-none-any.whl"] == "required by cm-kit 0.12.5"


def test_versions_compare_by_number_not_by_text(tmp_path: Path) -> None:
    _wheel(tmp_path, "cm_kit", "0.9.3")
    _wheel(tmp_path, "cm_kit", "0.13.0")
    plan = wheel_cleanup.plan(tmp_path, {})
    assert _names(plan.unused) == ["cm_kit-0.9.3-py3-none-any.whl"]


def test_a_file_that_is_no_wheel_is_left_alone(tmp_path: Path) -> None:
    (tmp_path / "SHA256SUMS.txt").write_text("x")
    (tmp_path / "broken.whl").write_text("x")
    _wheel(tmp_path, "cm_kit", "0.13.0")
    plan = wheel_cleanup.plan(tmp_path, {})
    assert plan.unused == []
    assert (tmp_path / "SHA256SUMS.txt").exists()


def test_delete_removes_the_unused_wheels_and_keeps_the_rest(tmp_path: Path) -> None:
    _wheel(tmp_path, "cm_kit", "0.12.8")
    _wheel(tmp_path, "cm_kit", "0.13.0")
    plan = wheel_cleanup.plan(tmp_path, {})
    wheel_cleanup.delete(plan)
    assert _names(list(tmp_path.glob("*.whl"))) == ["cm_kit-0.13.0-py3-none-any.whl"]


def test_the_text_lists_each_wheel_to_delete_and_each_kept_with_its_reason(
    tmp_path: Path,
) -> None:
    _wheel(tmp_path, "cm_kit", "0.12.8")
    _wheel(tmp_path, "cm_kit", "0.13.0")
    plan = wheel_cleanup.plan(tmp_path, {})
    shown = wheel_cleanup.text([plan], deleted=False)
    assert f"Folder: {tmp_path}" in shown
    assert "cm_kit-0.12.8-py3-none-any.whl" in shown and "unused" in shown
    assert "cm_kit-0.13.0-py3-none-any.whl" in shown and "newest" in shown
    assert shown.splitlines()[-1] == "Would delete 1 wheel. Run with --delete to delete them"
    assert wheel_cleanup.text([plan], deleted=True).splitlines()[-1] == "Deleted 1 wheel"


def test_the_kept_versions_are_each_workspace_pin_and_the_builds_pin() -> None:
    from kitcore import pin as kitpin

    pins = {
        "cm-workspace": kitpin.Pin("cm-kit", "0.13.0", {"cm-kit-platform": "0.2.0"}),
        "proto-workspace": kitpin.Pin("cm-kit", "0.12.5", {"cm-kit-platform": "0.1.0"}),
        "builds": kitpin.Pin("cm-kit", "0.13.0", {}),
    }
    kept = wheel_cleanup.pinned(pins)
    assert kept["cm-kit"] == {
        "0.13.0": "pinned by cm-workspace, builds",
        "0.12.5": "pinned by proto-workspace",
    }
    assert kept["cm-kit-platform"] == {
        "0.2.0": "pinned by cm-workspace",
        "0.1.0": "pinned by proto-workspace",
    }


def test_the_builds_pin_is_read_from_the_settings_branch_of_the_clone(tmp_path: Path) -> None:
    import subprocess

    def git(folder: Path, *args: str) -> None:
        subprocess.run(
            ["git", "-C", str(folder), "-c", "user.name=a", "-c", "user.email=a@b", *args],
            check=True,
            capture_output=True,
        )

    origin = tmp_path / "origin"
    origin.mkdir()
    git(origin, "init", "-q", "-b", "main")
    (origin / "workspace.toml").write_text(
        'format = 1\n[kit]\nname = "cm-kit"\nversion = "0.13.0"\n'
    )
    git(origin, "add", "workspace.toml")
    git(origin, "commit", "-q", "-m", "pin")
    clone = tmp_path / "clone"
    subprocess.run(["git", "clone", "-q", str(origin), str(clone)], check=True)
    found = wheel_cleanup.builds_pin(clone, "main")
    assert found is not None and found.version == "0.13.0"
    assert wheel_cleanup.builds_pin(clone, "other") is None
    assert wheel_cleanup.builds_pin(tmp_path, "main") is None


def test_the_cleanup_runs_in_the_kit_called_and_not_the_pinned_one() -> None:
    from cmkit import pin as pin_module

    assert ("workspace", "wheels") in pin_module.CALLED
