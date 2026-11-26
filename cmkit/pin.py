"""The workspace's pin: the run in its environment, the environment's build, and the check."""

import os
import sys
from collections.abc import Iterable
from dataclasses import dataclass
from importlib.metadata import distributions
from pathlib import Path
from typing import Any

from kitcore import environment as kitenv
from kitcore import pin as kitpin
from kitcore import wheels as kitwheels
from kitcore.formats import FormatFault

from cmkit import __version__, table
from cmkit import settings as settings_module
from cmkit import workspace as workspace_module
from cmkit.errors import Failure
from cmkit.settings_check import Fault

KIT = "cm-kit"
# The module packages of the CM tool's own release, which the pin names at the release.
RELEASE_MODULES = frozenset({"cm-kit-platform", "cmdb-kit"})
PINNED_RUN = "CM_PINNED_RUN"
VALUED = ("--workspace", "--project")
CALLED = {("workspace", "environment"), ("workspace", "wheels")}


def pin_of(folder: Path) -> kitpin.Pin | None:
    """Return the workspace's pin, or None where it has no workspace.toml."""
    return kitpin.read(workspace_module.workspace_file(folder), workspace_module.FORMATS)


def environment_of(folder: Path, version: str) -> Path:
    """Return the folder of a cm-kit version's environment in a workspace."""
    return kitenv.folder(workspace_module.envs(folder), KIT, version)


def program(env: Path) -> Path:
    """Return the path of cm in an environment."""
    return kitenv.command(env, "cm")


def _read(argv: list[str]) -> tuple[str | None, list[str], bool]:
    """Return the workspace option, the words of the command, and whether --kit is given."""
    workspace: str | None = None
    words: list[str] = []
    kit = False
    skip = False
    for index, item in enumerate(argv):
        if skip:
            skip = False
            continue
        if item in VALUED:
            skip = True
            if item == "--workspace" and index + 1 < len(argv):
                workspace = argv[index + 1]
            continue
        if item.startswith("--workspace="):
            workspace = item.split("=", 1)[1]
        elif item == "--kit" or item.startswith("--kit="):
            kit = True
        elif not item.startswith("-"):
            words.append(item)
    return workspace, words, kit


def workspace_option(argv: list[str]) -> tuple[str | None, list[str]]:
    """Return the workspace option a command gives, or None, with the words of the command."""
    workspace, words, _ = _read(argv)
    return workspace, words


def dispatch(argv: list[str]) -> int | None:
    """Run a command in the workspace's pinned environment; None to run it in this kit.

    Outcomes: None for a module with a workspace of its own, with no pin, a pin of this version,
    a pinned run of this version, or a command the kit called runs itself; the pinned cm's exit
    code; 2, with the reason, where
    the pin cannot be read, its environment is not built, or a pinned run is the wrong version.
    """
    workspace, words, kit = _read(argv)
    if (
        not words
        or tuple(words[:2]) in CALLED
        or (tuple(words[:2]) == ("workspace", "upgrade") and kit)
    ):
        return None
    from cmkit import extensions

    if words[0] in extensions.workspaces():
        return None
    running = os.environ.get(PINNED_RUN)
    if running and kitpin.same_version(running, __version__):
        return None
    folder = settings_module.workspace_folder(workspace)
    try:
        pin = pin_of(folder)
    except (kitpin.BadPin, FormatFault) as error:
        print(error, file=sys.stderr)
        return 2
    if pin is not None and pin.kit != KIT:
        print(_other_kit(folder, pin), file=sys.stderr)
        return 2
    if pin is None or kitpin.same_version(pin.version, __version__):
        return None
    if running:
        print(
            f"This pinned run is {KIT} {__version__}, not {running}. Build the environment"
            " again with cm workspace environment",
            file=sys.stderr,
        )
        return 2
    command = program(environment_of(folder, pin.version))
    if not command.is_file():
        print(
            f"{folder} runs {KIT} {pin.version}, whose environment is not built. Run cm workspace"
            " environment",
            file=sys.stderr,
        )
        return 2
    return kitenv.run(command, argv, {PINNED_RUN: pin.version})


def _other_kit(folder: Path, pin: kitpin.Pin) -> str:
    return f"{folder} runs {pin.kit}, not {KIT}, by its workspace.toml"


def wheels_folder(option: str | None, folder: Path) -> Path:
    """Return the wheel folder: the option, else the local file's line kit.wheels."""
    text = option or settings_module.local_kit(folder)[0]
    if not text:
        raise Failure(
            "No wheel folder: give --wheels, or the line kit.wheels in "
            f"{workspace_module.LOCAL_FILE}"
        )
    path = Path(text)
    if not path.is_dir():
        raise Failure(f"The wheel folder {path} is not a folder")
    return path


def _findings(wheels: Path, envs: list[Path] | None) -> list[kitwheels.Finding]:
    """Return the wheel check of the running environment, or of each environment given."""
    if envs is None:
        return kitwheels.check(wheels, distributions())
    return [f for env in envs for f in kitwheels.check(wheels, kitenv.installed(env))]


def _finding_lines(findings: list[kitwheels.Finding], wheels: Path) -> list[str]:
    off = [f for f in findings if f.state != kitwheels.MATCHES]
    if not off:
        return [f"Each installed wheel matches its copy in {wheels}"]
    return [
        f"{f.name} {f.version} {f.state}" + (f": {', '.join(f.changed)}" if f.changed else "")
        for f in off
    ]


def module_packages() -> list[str]:
    """Return the package of each module cm loads beside the kit, such as cm-kit-platform."""
    from cmkit import extensions

    return sorted({module.package for module in extensions.load()})


def pinned_versions(modules: Iterable[Any]) -> dict[str, str]:
    """Return the version the pin names for each module's package, by package.

    A package of the CM tool's own release is named at the release, the kit's version; another
    team's package at the version installed.
    """
    return {
        module.package: __version__ if module.package in RELEASE_MODULES else module.version
        for module in modules
    }


def module_versions() -> dict[str, str]:
    """Return the version the pin names for each module package cm loads beside the kit."""
    from cmkit import extensions

    return pinned_versions(extensions.load())


def _build(env: Path, wheels: Path, version: str, modules: dict[str, str] | None = None) -> str:
    """Build an environment with the kit's version and the modules.

    A pin's modules are installed at their versions. With none pinned, the environment takes
    the module packages installed beside the kit, at the versions the wheel folder has.
    """
    if modules:
        wanted = [f"{name}=={number}" for name, number in sorted(modules.items())]
        named = [f"{name} {number}" for name, number in sorted(modules.items())]
    else:
        wanted = named = module_packages()
    try:
        kitenv.build(env, wheels, [f"{KIT}=={version}", *wanted])
    except kitenv.BuildFailed as error:
        raise Failure(str(error)) from error
    listed = ", ".join([f"{KIT} {version}", *named])
    return f"Built {env} with {listed} from {wheels}"


def _pin_or_failure(folder: Path) -> kitpin.Pin | None:
    try:
        pin = pin_of(folder)
    except (kitpin.BadPin, FormatFault) as error:
        raise Failure(str(error)) from error
    if pin is not None and pin.kit != KIT:
        raise Failure(_other_kit(folder, pin))
    return pin


def environment(folder: Path, option: str | None) -> tuple[int, str]:
    """Build the environment of the workspace's pin, or confirm the built one.

    Outcomes: exit 0 with the environment built or found built and its wheels matching; exit 1
    where an installed wheel differs from the folder; Failure with no pin or no wheel folder.
    """
    pin = _pin_or_failure(folder)
    if pin is None:
        raise Failure(
            f"{folder} has no workspace.toml, so it runs the kit that is called. Run cm workspace"
            " upgrade to pin it"
        )
    wheels = wheels_folder(option, folder)
    env = environment_of(folder, pin.version)
    if program(env).is_file():
        lines = [f"{env} is built with {KIT} {pin.version}"]
    else:
        lines = [_build(env, wheels, pin.version, pin.modules)]
    findings = _findings(wheels, [env])
    lines += _finding_lines(findings, wheels)
    code = 1 if any(f.state != kitwheels.MATCHES for f in findings) else 0
    return code, "\n".join(lines)


def upgrade_to(folder: Path, version: str, option: str | None, dry_run: bool) -> int | None:
    """Run a cm-kit version's upgrade of the workspace in that version's environment.

    Outcomes: None for this kit's own version, which runs the upgrade itself, its environment
    built first where it is not, with the modules installed beside it; the version's exit code,
    its environment built first where it is not; Failure for a version earlier than the pin.
    """
    pin = _pin_or_failure(folder)
    current = pin.version if pin is not None else __version__
    if kitpin.version_key(version) < kitpin.version_key(current):
        raise Failure(
            f"{version} is earlier than the pin, {current}. To go back, restore a backup and"
            " its environment, as the Upgrades page says"
        )
    if kitpin.same_version(version, __version__):
        env = environment_of(folder, __version__)
        if not dry_run and not program(env).is_file():
            try:
                wheels = wheels_folder(option, folder)
            except Failure as error:
                print(f"{env} is not built: {error}. Then run cm workspace environment")
                return None
            print(_build(env, wheels, __version__, module_versions()), flush=True)
        return None
    env = environment_of(folder, version)
    if not program(env).is_file():
        print(_build(env, wheels_folder(option, folder), version), flush=True)
    argv = ["--workspace", str(folder), "workspace", "upgrade", *(["--dry-run"] if dry_run else [])]
    return kitenv.run(program(env), argv, {PINNED_RUN: version})


@dataclass(frozen=True)
class Listed:
    """A workspace the check reports: its name, folder, pinned version, and environment."""

    name: str
    folder: Path
    version: str
    built: bool
    problem: str = ""


def _listed_one(name: str, folder: Path) -> Listed:
    try:
        pin = pin_of(folder)
    except (kitpin.BadPin, FormatFault) as error:
        return Listed(name, folder, "", False, str(error))
    if pin is None:
        return Listed(name, folder, "", False)
    if pin.kit != KIT:
        return Listed(name, folder, "", False, _other_kit(folder, pin))
    built = program(environment_of(folder, pin.version)).is_file()
    return Listed(name, folder, pin.version, built)


def listed(folder: Path, named: dict[str, str]) -> list[Listed]:
    """Return this workspace, then each workspace the local file names, with its pin."""
    found = [_listed_one(folder.name, folder)]
    found += [_listed_one(name, Path(text)) for name, text in named.items()]
    return found


def faults(
    wheels: Path | None,
    findings: list[kitwheels.Finding],
    workspaces: list[Listed],
    named: str = "",
) -> list[Fault]:
    """Return the check's faults of the installed wheels and the listed workspaces' pins.

    Outcomes: Not checked with no wheel folder, or one named that is not a folder; Changed
    wheel; Bad wheel; Not in wheel folder; Bad pin; No pin; No environment.
    """
    found: list[Fault] = []
    if wheels is None:
        reason = (
            f"The wheel folder {named} is not a folder"
            if named
            else f"{workspace_module.LOCAL_FILE} names no wheel folder"
        )
        found.append(
            Fault("kit", "Not checked", "kit.wheels", f"{reason}, so the wheels are not checked")
        )
    for f in findings:
        if f.state == kitwheels.CHANGED:
            found.append(Fault(f.name, "Changed wheel", f.wheel, ", ".join(f.changed)))
        elif f.state == kitwheels.UNREADABLE:
            found.append(
                Fault(f.name, "Bad wheel", f.wheel, "the wheel is no zip file, or has no RECORD")
            )
        elif f.state == kitwheels.MISSING:
            found.append(
                Fault(
                    f.name,
                    "Not in wheel folder",
                    f"{f.name} {f.version}",
                    "installed, with no wheel of its name and version in the folder",
                )
            )
    for w in workspaces:
        if w.problem:
            found.append(Fault(w.name, "Bad pin", "workspace.toml", w.problem))
        elif not w.version:
            found.append(
                Fault(
                    w.name,
                    "No pin",
                    "workspace.toml",
                    f"{w.folder} has no workspace.toml, so it runs the kit that is called",
                )
            )
        elif not w.built:
            found.append(
                Fault(
                    w.name,
                    "No environment",
                    f"{KIT} {w.version}",
                    f"Run cm workspace environment in {w.folder}",
                )
            )
    return found


def listed_text(workspaces: list[Listed]) -> str:
    """Return the table of each listed workspace's pin and environment."""
    rows = [
        {
            "Workspace": w.name,
            "Folder": str(w.folder),
            "Kit": f"{KIT} {w.version}" if w.version else "no pin",
            "Environment": "built" if w.built else ("not built" if w.version else ""),
        }
        for w in workspaces
    ]
    return table.render(rows)


def check(folder: Path) -> tuple[list[Fault], list[Listed]]:
    """Return the faults of the installed wheels and the listed workspaces, and the list."""
    text, named = settings_module.local_kit(folder)
    workspaces = listed(folder, named)
    wheels = Path(text) if text and Path(text).is_dir() else None
    findings: list[kitwheels.Finding] = []
    if wheels is not None:
        others = [environment_of(w.folder, w.version) for w in workspaces if w.built and w.version]
        seen: set[tuple[str, str, str]] = set()
        for f in _findings(wheels, None) + _findings(wheels, others):
            if (f.name, f.version, f.state) not in seen:
                seen.add((f.name, f.version, f.state))
                findings.append(f)
    return faults(wheels, findings, workspaces, text), workspaces
