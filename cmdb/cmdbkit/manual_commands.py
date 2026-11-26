"""The `cmdb manual` command: a copy of the manual, with its values in each command."""

import shutil
from pathlib import Path

from cmdbkit import manual
from cmdbkit.report import FOUND, OK, show
from cmdbkit.settings import Refused, Settings


def fill_manual(found: Settings, docs: Path, as_json: bool, started: bool = True) -> int:
    """Write the filled copy under the output folder; exit 1 when a manual line is unused.

    A folder that is not started has no line of its own to be unused, and its report says so.
    """
    if not (docs / manual.HOME).is_file():
        raise Refused(f"{docs} has no {manual.HOME}; give the kit's docs folder")
    common, bash = manual.values(found)
    powershell = manual.powershell_values(found, common)
    out = found.folder / "output" / manual.FOLDER
    if docs.resolve() == out.resolve() or out.resolve() in docs.resolve().parents:
        raise Refused(f"{docs} is the filled copy; give the kit's docs folder")
    report = manual.Report(out)
    used: set[str] = set()
    left: set[str] = set()
    made: list[tuple[Path, Path | str]] = []
    for source in sorted(p for p in docs.rglob("*") if p.is_file()):
        target = out / source.relative_to(docs)
        if source.suffix != ".md":
            made.append((target, source))
            continue
        try:
            text = source.read_text(encoding="utf-8")
        except UnicodeDecodeError as error:
            raise Refused(f"{source} is not UTF-8 text") from error
        filled, page_used, page_left = manual.page(text, common, bash, powershell)
        made.append((target, filled))
        report.pages += 1
        report.filled += manual.blocks(filled) - manual.blocks(
            "\n".join(manual.generic(text.split("\n")))
        )
        used |= page_used
        left |= page_left
    if out.exists():
        shutil.rmtree(out)
    for target, content in made:
        target.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, Path):
            shutil.copyfile(content, target)
        else:
            target.write_text(content, encoding="utf-8", newline="\n")
    given = set(found.manual) | set(found.manual_bash) | set(found.manual_powershell)
    report.unused = sorted(given - used - manual.RETIRED) if started else []
    report.unstarted = None if started else found.folder
    report.fillable, report.powershell_left, report.left = manual.left_over(
        found, common, left, used
    )
    stated = {"folder": str(out), "settings_file": started}
    show(as_json, report.__dict__ | stated, manual.lines_of(report))
    return FOUND if report.unused else OK
