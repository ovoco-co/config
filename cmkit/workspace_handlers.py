"""Run the workspace verbs: each takes the parsed arguments and returns the exit code and text."""

import argparse
from pathlib import Path

from kitcore import pin as kitpin

from cmkit import api, settings, wheel_cleanup
from cmkit import pin as pin_module
from cmkit import workspace as workspace_module
from cmkit.errors import Failure
from cmkit.store import store


def upgrade(args: argparse.Namespace) -> tuple[int, str]:
    """Back up, move the store to the latest format, and pin the kit."""
    folder = api.settings_of(args).folder
    if args.kit:
        code = pin_module.upgrade_to(folder, args.kit, args.wheels, args.dry_run)
        if code is not None:
            return code, ""
    result = store.upgrade(folder, args.dry_run)
    return 0, store.upgrade_text(workspace_module.store(folder), result)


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
                f"No workspace folder {place}, which {workspace_module.LOCAL_FILE} names as"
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
