"""Pin the workspace to this kit: its version and the module packages installed beside it.

The workspace holds no data since record.db went (Phase 9, step 6), so its upgrade is its pin.
The CM database's own upgrade is `cm database upgrade`.
"""

from dataclasses import dataclass
from pathlib import Path

from kitcore import pin as kitpin

from cmkit import __version__, layout
from cmkit.errors import Failure


class PinFault(Failure):
    """The workspace's pin names another kit or a later version; the message says which."""


@dataclass(frozen=True)
class Pinned:
    """What an upgrade pins: the version, the one before, and the modules, or nothing."""

    pin: str
    pin_from: str
    modules: tuple[str, ...]
    dry_run: bool


def _modules() -> dict[str, str]:
    from cmkit import pin as pin_module

    return pin_module.module_versions()


def change(folder: Path) -> tuple[str, str]:
    """Return the version the upgrade pins, "" where the pin is this kit's, and the pin before.

    A pin of this kit's version is written again where its modules differ from those installed
    beside the kit, with no version before.

    Outcomes: the change; PinFault for a pin of another kit or of a later cm-kit; BadPin or a
    format fault for a pin that cannot be read.
    """
    current = kitpin.read(layout.workspace_file(folder), layout.FORMATS)
    if current is None:
        return __version__, ""
    if current.kit != "cm-kit":
        raise PinFault(f"{folder} runs {current.kit}, not cm-kit, by its workspace.toml")
    if kitpin.same_version(current.version, __version__):
        return (__version__, "") if current.modules != _modules() else ("", "")
    if kitpin.version_key(current.version) > kitpin.version_key(__version__):
        raise PinFault(
            f"{folder} runs cm-kit {current.version}, later than this kit, {__version__}"
        )
    return __version__, current.version


def upgrade(folder: Path, dry_run: bool) -> Pinned:
    """Pin the workspace to this kit where its pin differs, or say what it would pin."""
    pin, pin_from = change(folder)
    modules = tuple(f"{n} {v}" for n, v in sorted(_modules().items())) if pin else ()
    if pin and not dry_run:
        kitpin.write(
            layout.workspace_file(folder),
            kitpin.Pin("cm-kit", __version__, _modules()),
            layout.FORMATS,
        )
    return Pinned(pin, pin_from, modules, dry_run)


def text(result: Pinned) -> str:
    """Return what cm workspace upgrade prints."""
    if not result.pin:
        return f"workspace.toml pins cm-kit {__version__}; nothing to upgrade"
    named = f"cm-kit {result.pin}" + (
        f" with {', '.join(result.modules)}" if result.modules else ""
    )
    before = f", from {result.pin_from}" if result.pin_from else ""
    if result.dry_run:
        return "\n".join(
            [
                f"Would pin {named} in workspace.toml{before}",
                "Dry run: nothing changed. Run cm workspace upgrade to make this change",
            ]
        )
    return f"Pinned {named} in workspace.toml{before}"
