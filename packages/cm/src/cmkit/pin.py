"""The workspace's pin: the run in its environment, and the environment's build."""

import os
import sys
from collections.abc import Iterable
from importlib.metadata import distributions
from pathlib import Path
from typing import Any

from kitcore import environment as kitenv
from kitcore import pin as kitpin
from kitcore import wheels as kitwheels
from kitcore.formats import FormatFault

from cmkit import __version__, layout
from cmkit import settings as settings_module
from cmkit.errors import Failure

KIT = "cm-kit"
# The module packages of the CM tool's own release, which the pin names at the release.
RELEASE_MODULES = frozenset({"cm-kit-platform", "cmdb-kit"})
PINNED_RUN = "CM_PINNED_RUN"
VALUED = ("--workspace", "--project")
CALLED = {("workspace", "environment"), ("workspace", "wheels")}


def pin_of(folder: Path) -> kitpin.Pin | None:
    """Return the workspace's pin, or None where it has no workspace.toml."""
    return kitpin.read(layout.workspace_file(folder), layout.FORMATS)


def environment_of(folder: Path, version: str) -> Path:
    """Return the folder of a cm-kit version's environment in a workspace."""
    return kitenv.folder(layout.envs(folder), KIT, version)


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
        print(other_kit(folder, pin), file=sys.stderr)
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


def other_kit(folder: Path, pin: kitpin.Pin) -> str:
    """Return the message for a workspace another kit pins."""
    return f"{folder} runs {pin.kit}, not {KIT}, by its workspace.toml"


def wheels_folder(option: str | None, folder: Path) -> Path:
    """Return the wheel folder: the option, else the local file's line kit.wheels."""
    text = option or settings_module.local_kit(folder)[0]
    if not text:
        raise Failure(
            f"No wheel folder: give --wheels, or the line kit.wheels in {layout.LOCAL_FILE}"
        )
    path = Path(text)
    if not path.is_dir():
        raise Failure(f"The wheel folder {path} is not a folder")
    return path


def wheel_findings(wheels: Path, envs: list[Path] | None) -> list[kitwheels.Finding]:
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
        raise Failure(other_kit(folder, pin))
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
    findings = wheel_findings(wheels, [env])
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
