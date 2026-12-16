"""Run the workspace verbs: each takes the parsed arguments and returns the exit code and text."""

import argparse
from pathlib import Path

from kitcore import pin as kitpin

from cmkit import layout, settings
from cmkit import pin as pin_module
from cmkit.errors import Failure
from cmkit.workspace import upgrade as workspace_upgrade
from cmkit.workspace import wheels as wheel_cleanup


def upgrade(args: argparse.Namespace) -> tuple[int, str]:
    """Pin the workspace to this kit, or to the kit named."""
    folder = settings.workspace_folder(args.workspace)
    if args.kit:
        code = pin_module.upgrade_to(folder, args.kit, args.wheels, args.dry_run)
        if code is not None:
            return code, ""
    return 0, workspace_upgrade.text(workspace_upgrade.upgrade(folder, args.dry_run))


def environment(args: argparse.Namespace) -> tuple[int, str]:
    """Build the environment of the kit the workspace pins."""
    return pin_module.environment(settings.workspace_folder(args.workspace), args.wheels)


def wheels(args: argparse.Namespace) -> tuple[int, str]:
    """List the wheels that no pin uses, and delete them with --delete."""
    folder = settings.workspace_folder(args.workspace)
    wheels = pin_module.wheels_folder(args.wheels, folder)
    _, named = settings.local_kit(folder)
    pins: dict[str, kitpin.Pin] = {}
    for name, place in [(folder.name, folder), *((n, Path(f)) for n, f in named.items())]:
        if not place.is_dir():
            raise Failure(
                f"No workspace folder {place}, which {layout.LOCAL_FILE} names as"
                f" {name}; correct the line, so no wheel it pins is deleted"
            )
        found = pin_module.pin_of(place)
        if found is not None:
            pins[name] = found
    try:
        branch = str(settings.read_app(folder).get("settings", {}).get("branch", "main"))
    except (settings.NoSettingsFile, settings.BadSettingsFile, settings.SettingMissing):
        branch = "main"
    builds = wheel_cleanup.builds_pin(folder, branch)
    if builds is not None:
        pins["builds"] = builds
    others = [Path(f) for f in args.folder]
    for other in others:
        if not other.is_dir():
            raise Failure(f"No folder {other}")
    plans = [wheel_cleanup.plan(wheels, wheel_cleanup.pinned(pins))]
    plans += [wheel_cleanup.plan(other, {}) for other in others]
    if args.delete:
        for each in plans:
            wheel_cleanup.delete(each)
    return 0, wheel_cleanup.text(plans, args.delete)
