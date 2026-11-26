"""Checks the manual against the kit: the index, the links, the commands, and the page layout."""

import argparse
import re
import shutil
import tempfile
from pathlib import Path

import pytest
from kitcore import manual as kitmanual

from cmkit import cli, settings
from cmkit.record import manual
from cmkit.store import types
from cmkit.warehouse import plan
from tests.unit.warehouse_catalog import cm_listing

pytestmark = pytest.mark.usefixtures("kit_alone")

SOURCE = Path(__file__).parent.parent.parent / "docs"


def _assembled() -> Path:
    """Return a folder with the manual's pages assembled as the kit assembles them."""
    folder = Path(tempfile.mkdtemp(prefix="cm-manual-")) / "docs"
    for source, rest in manual._pages(manual.folders(SOURCE)):
        target = folder / rest
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
    return folder


DOCS = _assembled()
PAGES = sorted(DOCS.rglob("*.md"))
PLATFORM_DOCS = SOURCE.parent / "platform" / "docs"
PLATFORM_PAGES = {DOCS / p.relative_to(PLATFORM_DOCS) for p in PLATFORM_DOCS.rglob("*.md")}
HOME = DOCS / "Manual.md"
# The CMDB's pages keep a manual of their own under CMDB/, with their own reference pages.
CMDB = DOCS / "CMDB"
PARTS = (
    "Introduction",
    "Installation",
    "Configuration",
    "User-Guide",
    "Reference",
    "Maintenance",
    "Troubleshooting",
)
SECTIONS = [DOCS / f"{name}.md" for name in PARTS]
SETUP = [
    p
    for part in ("Installation", "Configuration", "Maintenance")
    for p in sorted((DOCS / part).glob("*.md"))
]
CHAPTERS = sorted((DOCS / "User-Guide").rglob("*.md"))
LINK = re.compile(r"\[[^\]]+\]\(([^)#]+\.md)(?:#[^)]*)?\)")
FENCE = re.compile(r"^\s*```(\w*)\s*$")
LABEL = {"powershell": "PowerShell:", "bash": "Git Bash:"}


def relative(page: Path) -> str:
    return str(page.relative_to(DOCS))


def placeholders_of(page: Path) -> Path:
    """Return the placeholders page of the manual a page is part of, cm-kit's or the CMDB's."""
    return (CMDB if CMDB in page.parents else DOCS) / "Reference" / "Placeholders.md"


def to_come(page: Path) -> bool:
    return "This page is written when the" in page.read_text()


def written(page: Path) -> bool:
    return not to_come(page)


def section_of(page: Path, heading: str) -> str:
    """Return the text of one of a page's sections, from its heading to the next of its level."""
    kept: list[str] = []
    inside = False
    fenced = False
    for line in page.read_text().splitlines():
        if line.lstrip().startswith("```"):
            fenced = not fenced
        if not fenced and line.startswith("## "):
            inside = line == f"## {heading}"
        if inside:
            kept.append(line)
    return "\n".join(kept)


def blocks(page: Path | str) -> list[tuple[str, str, list[str]]]:
    """Return each fenced block as its language, the line above it, and its lines."""
    found: list[tuple[str, str, list[str]]] = []
    inside: tuple[str, str, list[str]] | None = None
    last_text = ""
    text = page if isinstance(page, str) else page.read_text()
    for line in text.splitlines():
        fence = FENCE.match(line)
        if fence and inside is None:
            inside = (fence.group(1), last_text, [])
        elif fence and inside is not None:
            found.append(inside)
            inside = None
            last_text = ""
        elif inside is not None:
            inside[2].append(line.strip())
        elif line.strip():
            last_text = line.strip()
    return found


def links(page: Path) -> set[Path]:
    return {(page.parent / target).resolve() for target in LINK.findall(page.read_text())}


def test_the_home_page_links_every_section_page() -> None:
    assert {s.resolve() for s in SECTIONS} <= links(HOME)


def test_every_page_is_listed_on_its_section_page() -> None:
    missing = [
        relative(page)
        for section in SECTIONS
        for page in sorted((DOCS / section.stem).glob("*.md"))
        if page.resolve() not in links(section)
    ]
    assert missing == []


def test_every_page_is_in_its_folder_order_file_and_no_other_name_is() -> None:
    wrong: list[str] = []
    folders = sorted({page.parent for page in PAGES})
    for folder in folders:
        listed = (folder / ".order").read_text().split()
        names = sorted(p.stem for p in folder.glob("*.md"))
        if sorted(listed) != names:
            wrong.append(f"{folder.name}: {sorted(set(listed) ^ set(names))}")
    assert wrong == []


def ordered(folder: Path) -> list[str]:
    return (folder / ".order").read_text().split()


def test_each_section_page_lists_its_pages_in_the_order_its_folder_gives() -> None:
    wrong: list[str] = []
    for section in SECTIONS:
        text = section.read_text()
        listed: dict[Path, list[str]] = {}
        for target in re.findall(rf"^\| \[[^\]]+\]\(({section.stem}/[^)#]+)\.md\)", text, re.M):
            folder, name = (DOCS / target).parent, Path(target).stem
            if name not in listed.setdefault(folder, []):
                listed[folder].append(name)
        for folder, names in listed.items():
            if names != [name for name in ordered(folder) if name in names]:
                wrong.append(f"{section.name}: {folder.name}")
    assert wrong == []


def headings(page: Path, level: int = 2) -> list[str]:
    """Return a page's headings of one level, read outside its code fences."""
    found: list[str] = []
    fenced = False
    for line in page.read_text().splitlines():
        if line.lstrip().startswith("```"):
            fenced = not fenced
        elif not fenced and line.startswith("#" * level + " "):
            found.append(line[level + 1 :])
    return found


@pytest.mark.parametrize("page", CHAPTERS, ids=lambda p: p.name)
def test_a_chapter_says_what_the_reader_needs_once_and_ends_with_its_troubleshooting(
    page: Path,
) -> None:
    found = headings(page)
    assert found.count("Before You Begin") <= 1, f"{page.name} has more than one Before You Begin"
    if "Before You Begin" in found:
        assert found[0] == "Before You Begin", f"{page.name} opens with another section"
    assert found[-1] == "Troubleshooting", f"{page.name} does not end with Troubleshooting"
    assert "Prerequisites" not in found and "Steps" not in found and "Failures" not in found


@pytest.mark.parametrize("page", SETUP, ids=lambda p: p.name)
def test_a_setup_page_has_sections_with_commands_then_its_check_and_troubleshooting(
    page: Path,
) -> None:
    found = headings(page)
    assert found[-1] == "Troubleshooting", f"{page.name} does not end with Troubleshooting"
    assert "Check" in found, f"{page.name} has no Check"
    assert "Steps" not in found and "Failures" not in found and "Prerequisites" not in found
    assert blocks(page), f"{page.name} has no command"


def test_no_heading_is_a_step_marked_for_a_network() -> None:
    marked = [
        f"{relative(page)}: {line}"
        for page in PAGES
        for line in page.read_text().splitlines()
        if re.match(r"^#{2,4} .+ \((A|B|A/B)\)$", line)
    ]
    assert marked == []


def test_every_file_is_named_for_its_title_so_the_wiki_shows_the_title() -> None:
    wrong = [
        relative(page)
        for page in PAGES
        if page.read_text().splitlines()[0] != "# " + page.stem.replace("-", " ")
    ]
    assert wrong == []


def test_every_link_reaches_a_page() -> None:
    broken = [
        f"{relative(page)} -> {target}"
        for page in PAGES
        for target in LINK.findall(page.read_text())
        if not (page.parent / target).is_file()
    ]
    assert broken == []


def test_every_page_opens_with_a_paragraph_under_its_title() -> None:
    bare: list[str] = []
    for page in PAGES:
        lines = page.read_text().splitlines()
        if len(lines) < 3 or lines[1] != "" or not lines[2] or lines[2].startswith(("#", "|", "-")):
            bare.append(relative(page))
    assert bare == []


def test_every_cm_command_in_a_command_block_is_one_the_kit_has() -> None:
    from cmdbkit import cli as cmdb_cli

    parser = cli._parser()
    # cm cmdb hands its words to the CMDB module's own parser, the module these tests hide
    cmdb_parser = cmdb_cli.parser()
    unknown: list[str] = []
    for page in PAGES:
        if page in PLATFORM_PAGES:
            continue
        for language, _, lines in blocks(page):
            if language not in LABEL:
                continue
            for line in lines:
                if not line.startswith("cm "):
                    continue
                command = re.split(r"\s[|>]\s", line)[0]
                argv = [re.sub(r"<[^>]+>", "1", word) for word in command.split()[1:]]
                try:
                    if argv[:1] == ["cmdb"]:
                        cmdb_parser.parse_args(argv[1:])
                    else:
                        parser.parse_args(argv)
                except SystemExit as stop:
                    if stop.code not in (0, None):
                        unknown.append(f"{relative(page)}: {line}")
    assert unknown == []


def test_every_shell_block_has_its_own_shell_named_on_the_line_above() -> None:
    unlabelled = [
        f"{relative(page)}: {lines[0] if lines else ''}"
        for page in PAGES
        for language, above, lines in blocks(page)
        if language in LABEL and above != LABEL[language]
    ]
    assert unlabelled == []


def test_every_command_is_given_in_powershell_and_then_in_bash() -> None:
    unpaired: list[str] = []
    for page in PAGES:
        shells = [language for language, _, _ in blocks(page) if language in LABEL]
        if shells != ["powershell", "bash"] * (len(shells) // 2) or len(shells) % 2:
            unpaired.append(relative(page))
    assert unpaired == []


def test_no_page_points_at_a_step_by_its_number() -> None:
    numbered = [
        f"{relative(page)}: {found.group(0)}"
        for page in PAGES
        for found in re.finditer(r"\b[Ss]teps? \d+", page.read_text())
    ]
    assert numbered == []


def numbered_items(page: Path) -> list[str]:
    """Return each numbered list item of a page outside its fenced blocks."""
    found: list[str] = []
    inside = False
    for line in page.read_text().splitlines():
        if FENCE.match(line.strip()):
            inside = not inside
        elif not inside and re.match(r"^\s*\d+\. ", line):
            found.append(line.strip()[:40])
    return found


def test_no_page_has_a_numbered_item() -> None:
    numbered = [f"{relative(page)}: {item}" for page in PAGES for item in numbered_items(page)]
    assert numbered == []


def test_no_page_points_at_a_step_as_the_step_that() -> None:
    pattern = re.compile(
        r"\bin (the|its) steps? that\b|\bits steps? that\b|\b[Tt]he (first |last )?step of \["
        r"|\b(in|from|by) (the|its) (first|last) step\b"
        r"|\bas the steps? (above|before|that \w+) gives?\b"
        r"|\bgives the step that\b|\bthe step that writes the test\b"
    )
    pointing = [
        f"{relative(page)}: {found.group(0)}"
        for page in PAGES
        for found in pattern.finditer(page.read_text())
    ]
    assert pointing == []


def test_no_page_states_a_count_of_record_types() -> None:
    stale = [
        relative(page) for page in PAGES if re.search(r"with \d+ record types", page.read_text())
    ]
    assert stale == []


def test_every_placeholder_a_page_uses_is_named_on_the_placeholders_page() -> None:
    pattern = re.compile(r"<[a-z][a-z-]*>")
    named = {
        page: set(pattern.findall(page.read_text())) for page in {placeholders_of(p) for p in PAGES}
    }
    unnamed = sorted(
        {
            f"{relative(page)}: {found}"
            for page in PAGES
            for found in pattern.findall(page.read_text())
            if found not in named[placeholders_of(page)]
        }
    )
    assert unnamed == []


def test_the_records_page_is_what_the_kit_generates() -> None:
    assert (DOCS / "Reference" / "Records.md").read_text() == types.markdown() + "\n"


def test_the_system_map_names_each_record_type_and_each_warehouse_table() -> None:
    page = (DOCS / "Reference" / "System-Map.md").read_text()
    names = [t.name for t in types.RECORD_TYPES] + [
        t.name for t in plan.plan(cm_listing(), "wh").tables
    ]
    assert [name for name in names if f"`{name}`" not in page] == []


def _commands(parser: argparse.ArgumentParser, prefix: str = "cm") -> list[tuple[str, list[str]]]:
    """Return each leaf command with the options it takes."""
    found: list[tuple[str, list[str]]] = []
    subparsers = [a for a in parser._actions if isinstance(a, argparse._SubParsersAction)]
    options = [o for a in parser._actions for o in a.option_strings if o.startswith("--")]
    choices = [c for a in parser._actions if not a.option_strings and a.choices for c in a.choices]
    if not subparsers:
        names = [f"{prefix} {c}" for c in choices if isinstance(c, str)] or [prefix]
        return [(name, options) for name in names]
    for action in subparsers:
        for name, child in action.choices.items():
            found += _commands(child, f"{prefix} {name}")
    return found


def test_the_commands_page_names_every_command_and_every_option() -> None:
    page = (DOCS / "Reference" / "Commands.md").read_text()
    parser = cli._parser()
    absent = [o for a in parser._actions for o in a.option_strings if o.startswith("--")]
    absent = [o for o in absent if f"`{o}" not in page]
    for name, options in _commands(parser):
        section = _section(page, name)
        if not section:
            absent.append(name)
        absent += [f"{name} {o}" for o in options if o != "--help" and o not in section]
    assert absent == []


def _section(page: str, name: str) -> str:
    """Return the text under a command's heading on the Commands page, or an empty string."""
    lines = page.splitlines()
    heading = f"### `{name}"
    for index, line in enumerate(lines):
        if line.startswith(heading) and line[len(heading)] in " `":
            body = []
            for following in lines[index + 1 :]:
                if following.startswith("#"):
                    break
                body.append(following)
            return "\n".join([line, *body])
    return ""


def test_the_reports_page_says_what_every_command_prints() -> None:
    page = (DOCS / "Reference" / "Reports.md").read_text()
    absent = [name for name, _ in _commands(cli._parser()) if f"`{name}" not in page]
    assert absent == []


def test_every_sheet_a_command_reads_has_its_layout_on_a_reference_page() -> None:
    pages = "".join(p.read_text() for p in (DOCS / "Reference").glob("*-Files.md"))
    readers = [name for name, _ in _commands(cli._parser()) if "-file>" in _usage(name)]
    absent = [name for name in readers if f"`{name}`" not in pages]
    assert absent == []


def _usage(name: str) -> str:
    page = (DOCS / "Reference" / "Commands.md").read_text()
    return _section(page, name).splitlines()[0] if _section(page, name) else ""


def test_the_settings_file_page_names_every_line_the_settings_read() -> None:
    page = (DOCS / "Reference" / "Settings-File.md").read_text()
    source = (Path(cli.__file__).parent / "settings.py").read_text()
    keys = set(re.findall(r'(?:tracking|output|intake|code)\.get\("(\w+)"\)', source))
    keys |= set(re.findall(r'_required\(\w+, "\w+", "(\w+)"\)', source))
    assert sorted(k for k in keys if f"`{k}`" not in page and f"`intake.{k}`" not in page) == []


def test_the_settings_file_page_gives_every_section_and_line_the_kit_knows() -> None:
    page = (DOCS / "Reference" / "Settings-File.md").read_text()
    missing = [
        f"{section}.{line}" if line else section
        for section, lines in settings.KNOWN.items()
        for line in ("", *(lines or ()))
        if (f"The section name is `{section}`" if not line else f"`{line}`") not in page
        and f"[{section}.{line}]" not in page
    ]
    designs = page[page.index("## Designs Section") :].split("\n## ")[0]
    missing += [
        f"designs.{line}" for line in settings.DESIGN_LINES if f"| `{line}` |" not in designs
    ]
    assert missing == []


def test_two_pointers_name_the_heading_their_page_has() -> None:
    server = section_of(DOCS / "Configuration" / "Server-Project.md", "Troubleshooting")
    assert "Prerequisites" not in server and "scopes under Before You Begin" in server
    name = (DOCS / "User-Guide" / "cm-kit" / "Releases.md").read_text()
    assert "on Release under Tag Forms" not in name
    assert "Tag Forms under Release Kinds" in name


SETTINGS_LINE = re.compile(r"`([a-z_]+(?:\.[a-z_]+|\.<repository>)+)`")


def conventions_lines() -> list[str]:
    """Return each settings line the Conventions page names in a Stated in column."""
    named: list[str] = []
    column: int | None = None
    for line in (DOCS / "Reference" / "Conventions.md").read_text().splitlines():
        cells = [cell.strip() for cell in line.split("|")]
        if "Stated in" in cells:
            column = cells.index("Stated in")
        elif not line.startswith("|"):
            column = None
        elif column is not None:
            named += SETTINGS_LINE.findall(cells[column])
    return named


def known_line(name: str) -> bool:
    """Say whether the settings read a line written with its section, as the page writes it."""
    reviewer = "policies.required_reviewers."
    table = "code.repositories.<repository>."
    if name.startswith(table):
        return name.removeprefix(table) in settings.REPOSITORY_LINES
    if name.startswith(reviewer):
        fields = settings.RequiredReviewer.__dataclass_fields__
        return name.removeprefix(reviewer) in fields
    section, _, line = name.partition(".")
    return line in (settings.KNOWN.get(section) or ())


def test_each_settings_line_the_conventions_page_names_is_one_the_settings_read() -> None:
    named = conventions_lines()
    assert len(named) > 20
    assert sorted({name for name in named if not known_line(name)}) == []


def test_a_line_the_settings_do_not_read_is_not_a_known_line() -> None:
    assert not known_line("code.branch_prefix")
    assert not known_line("code.repositories.<repository>.pipeline")
    assert not known_line("policies.required_reviewers.people")
    assert known_line("code.repositories.<repository>.build")


def test_each_group_default_the_conventions_page_gives_is_the_settings_default(
    tmp_path: Path,
) -> None:
    (tmp_path / "settings.toml").write_text('[workspace]\nname = "Demo"\nnetwork = "north"\n')
    found = settings.load(tmp_path)
    page = (DOCS / "Reference" / "Conventions.md").read_text()
    defaults = {
        "work_tracking.approver_group": found.approver_group,
        "code.team_lead_group": found.team_lead_group,
        "code.project_lead_group": found.project_lead_group,
        "work_tracking.approved_state": found.approved_state,
        "code.unit_test_evidence": found.unit_test_evidence,
    }
    rows = [line for line in page.splitlines() if line.startswith("|")]
    for line, default in defaults.items():
        row = next(r for r in rows if f"`{line}`" in r)
        assert f"`{default}`" in row, line
    tags = next(r for r in rows if r.startswith("| Tag groups"))
    assert [g for g in found.tag_groups if f"`{g}`" not in tags] == []


def test_the_gate_page_installs_and_runs_the_kit_as_the_template_does() -> None:
    # The pages show the Windows agent alone, since the system runs on Windows.
    from cmkit.pipeline import template

    gate = section_of(DOCS / "Configuration" / "Pipelines.md", "Deployment Gate")
    printed = [line.strip() for line in template.render("windows").splitlines()]
    shown = [yaml for language, _, yaml in blocks(gate) if language == "yaml"]
    assert len(shown) == 2
    differing = [
        line
        for yaml in shown
        for line in yaml
        if line
        and not line.startswith("condition:")
        and line.replace(" --stop", "", 1) not in printed
    ]
    assert differing == []


def test_no_setup_page_has_a_step_for_linux() -> None:
    labels = re.compile(r"^On a Linux (agent|computer)", re.M)
    with_steps = [
        relative(page)
        for page in PAGES
        if labels.search(page.read_text()) or any("Linux" in h for h in headings(page))
    ]
    assert with_steps == []


def test_no_page_uses_bold() -> None:
    assert [relative(page) for page in PAGES if "**" in page.read_text()] == []


def test_each_step_of_the_walk_is_a_section_of_a_page_its_part_lists() -> None:
    from cmkit.record import walk

    for step in walk.all_steps():
        part = (DOCS / f"{step.section}.md").read_text()
        assert f"[{step.page}]({step.section}/{step.file})" in part, step.name
        page = DOCS / step.section / step.file
        assert page.is_file(), step.name
        if step.heading:
            assert step.heading in headings(page), step.name


def test_the_installation_steps_of_the_walk_follow_the_order_of_the_part() -> None:
    from cmkit.record import walk

    part = (DOCS / "Installation.md").read_text()
    order = re.findall(r"^\| \[([^\]]+)\]\(Installation/", part, re.M)
    steps = [s.page for s in walk.all_steps() if s.section == "Installation"]
    assert steps == sorted(steps, key=order.index)


FIRST_USE = ("Work Item Load", "Branch List", "Control Change")


def test_the_first_use_steps_follow_the_order_first_use_names_them() -> None:
    from cmkit.record import walk

    paragraph = (DOCS / "User-Guide.md").read_text().split("## First Use")[1]
    named = sorted(FIRST_USE, key=paragraph.index)
    assert [s.name for s in walk.all_steps() if s.name in FIRST_USE] == named
    assert [s.key for s in walk.all_steps() if s.name in FIRST_USE] == ["S4", "S5", "S6"]


PLACEHOLDER_ROW = re.compile(r"^\| (`<[^|]+) \| ([^|]*) \| ([^|]*) \|$")


def placeholder_rows() -> list[tuple[str, str, str]]:
    """Return each Placeholders row as its names cell, its value cell, and who gives it."""
    rows = []
    for line in (DOCS / "Reference" / "Placeholders.md").read_text().splitlines():
        found = PLACEHOLDER_ROW.match(line)
        if found:
            rows.append((found.group(1), found.group(2).strip(), found.group(3).strip()))
    return rows


def settings_backed() -> set[str]:
    return {
        name
        for names, _, given in placeholder_rows()
        if "settings file" in given
        for name in re.findall(r"<([a-z][a-z0-9-]*)>", names)
    }


def filled_block_placeholders() -> dict[str, set[str]]:
    """Return each placeholder a block the fill fills uses, with the pages that use it."""

    found: dict[str, set[str]] = {}
    for page in PAGES:
        for language, _, lines in blocks(page):
            if language in kitmanual.FILLED:
                for line in lines:
                    for name in re.findall(r"<([a-z][a-z0-9-]*)>", line):
                        found.setdefault(name, set()).add(relative(page))
    return found


def test_the_placeholders_the_settings_file_gives_are_the_ones_the_fill_fills() -> None:
    from cmkit.record import manual

    assert settings_backed() == set(manual.FILLABLE)


def test_every_placeholder_of_a_filled_block_is_a_row_and_every_fillable_one_is_used() -> None:
    from cmkit.record import manual

    rows = {
        page: set(re.findall(r"<([a-z][a-z0-9-]*)>", page.read_text()))
        for page in {placeholders_of(p) for p in PAGES}
    }
    used = filled_block_placeholders()
    unrowed = {
        name
        for name, pages in used.items()
        for page in pages
        if name not in rows[placeholders_of(DOCS / page)]
    }
    assert sorted(unrowed) == []
    assert sorted(set(manual.FILLABLE) - set(used)) == []


def test_no_command_block_has_a_literal_where_a_settings_backed_placeholder_belongs() -> None:
    examples = {
        example: name
        for names, value, given in placeholder_rows()
        if "settings file" in given
        for name in re.findall(r"<([a-z0-9-]+)>", names)
        for example in re.findall(r"such as `([^`]+)`", value)
    }
    found = sorted(
        f"{relative(page)}: {example} stands where <{name}> belongs"
        for page in PAGES
        for language, _, lines in blocks(page)
        if language in LABEL
        for line in lines
        for example, name in examples.items()
        if re.search(rf"(?<![\w<-]){re.escape(example)}(?![\w>-])", line)
        and f"<{name}>" not in line
    )
    assert found == []


PLACEHOLDER = re.compile(r"<([a-z][a-z0-9-]*)>")


def test_each_manual_line_a_page_gives_fills_a_placeholder_a_command_names() -> None:
    named = {
        name
        for page in PAGES
        for language, _, lines in blocks(page)
        if language in LABEL
        for line in lines
        for name in PLACEHOLDER.findall(line)
    }
    given = {
        f"{relative(page)}: {line.split('=')[0].strip()}"
        for page in PAGES
        for language, _, lines in blocks(page)
        if language == "toml" and lines and lines[0] == "[manual]"
        for line in lines[1:]
        if "=" in line and line.split("=")[0].strip() not in named
    }
    assert given == set()


CMDB_NOUNS = (
    "start|resume|restart|tables|records|sets|cutover|attest|wave|workbooks|exchange|library"
    "|model|trial|manual|backup|rebuild"
)
BARE_CMDB = re.compile(
    rf"(?<![\w/\\.<>-])(?<!cm )cmdb (?=(?:{CMDB_NOUNS}|--workspace|--json|--version|--help)\b)"
)
ALIAS = "`cmdb` is an alias of `cm cmdb`"


def test_no_page_tells_the_reader_to_type_cmdb_but_the_page_of_its_alias() -> None:
    told = sorted(
        f"{relative(page)}:{number}"
        for page in PAGES
        for number, line in enumerate(page.read_text().split("\n"), start=1)
        if BARE_CMDB.search(line) and ALIAS not in page.read_text()
    )
    assert told == []
    assert [relative(page) for page in PAGES if ALIAS in page.read_text()] == [
        str(Path("CMDB") / "Reference" / "Commands.md")
    ]


# The CMDB module installs from the release's wheel folder into the kit's environment, from the
# one clone, so no page names an environment, a wheel folder, or a clone of the CMDB's own.
OWN_INSTALL = ("<cmdb-env>", "<cmdb-wheel-folder>", "<cmdb-kit-folder>", "<cmdb-kit-address>")


def test_no_page_names_an_environment_wheel_folder_or_clone_of_the_cmdb_s_own() -> None:
    named = sorted(
        f"{relative(page)}: {placeholder}"
        for page in PAGES
        for placeholder in OWN_INSTALL
        if placeholder in page.read_text()
    )
    assert named == []
