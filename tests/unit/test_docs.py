"""Checks the manual against the kit: the index, the links, the commands, and the page layout."""

import argparse
import re
from pathlib import Path

import pytest

from cmkit import cli, settings
from cmkit.record import types
from cmkit.warehouse import plan
from tests.unit.warehouse_catalog import cm_listing

DOCS = Path(__file__).parent.parent.parent / "docs"
PAGES = sorted(DOCS.rglob("*.md"))
HOME = DOCS / "Manual.md"
SECTIONS = [DOCS / f"{name}.md" for name in ("Overviews", "Tasks", "Administration", "Reference")]
LINK = re.compile(r"\[[^\]]+\]\(([^)#]+\.md)(?:#[^)]*)?\)")
FENCE = re.compile(r"^\s*```(\w*)\s*$")
LABEL = {"powershell": "PowerShell:", "bash": "Bash:"}


def relative(page: Path) -> str:
    return str(page.relative_to(DOCS))


def to_come(page: Path) -> bool:
    return "This page is written when the" in page.read_text()


def written(page: Path) -> bool:
    return not to_come(page)


def blocks(page: Path) -> list[tuple[str, str, list[str]]]:
    """Return each fenced block as its language, the line above it, and its lines."""
    found: list[tuple[str, str, list[str]]] = []
    inside: tuple[str, str, list[str]] | None = None
    last_text = ""
    for line in page.read_text().splitlines():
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


HOW_TOS = [p for p in PAGES if p.parent.name == "Tasks" and written(p)]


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
    for folder in [DOCS, *(DOCS / s.stem for s in SECTIONS)]:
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
        if "## First Use" in text:
            text = text[text.index("## First Use") :]
        listed = []
        for target in re.findall(rf"^\| \[[^\]]+\]\(({section.stem}/[^)#]+)\.md\)", text, re.M):
            name = Path(target).stem
            if name not in listed:
                listed.append(name)
        order = [name for name in ordered(DOCS / section.stem) if name in listed]
        if listed != order:
            wrong.append(section.name)
    assert wrong == []


# A page's prerequisites can point ahead for a detail or for a case that applies later, as these do.
POINTERS_AHEAD = {
    ("First-Run", "Build-The-Kit-Wheel-Folder"),
    ("Record-The-Control-Change", "Bring-The-Decisions-To-The-Builds"),
    ("Accept-A-Commit-On-The-Branch", "Run-The-Baseline-Audit"),
    ("Set-Up-The-Pull-Request-Build", "Require-The-Pipeline-On-Pull-Requests"),
    ("Add-ATC-To-A-Repository", "Write-The-ATC-Files-For-A-Change"),
    ("Use-ATC-With-The-Kit", "Run-The-Unit-Test-Audit"),
    ("Use-ATC-With-The-Kit", "Load-And-Audit-A-Release"),
    ("Write-The-ATC-Files-For-A-Change", "Produce-The-Trace-Reports-Of-A-Release"),
    ("Fix-The-File-To-Component-Map", "Produce-A-Model-Excerpt"),
}


def test_a_task_pages_prerequisites_name_only_task_pages_before_it() -> None:
    order = ordered(DOCS / "Tasks")
    later: list[str] = []
    for page in HOW_TOS:
        text = page.read_text()
        if "## Prerequisites" not in text:
            continue
        prerequisites = text.split("## Prerequisites")[1].split("\n## ")[0]
        for target in LINK.findall(prerequisites):
            name = Path(target).stem
            ahead = name in order and order.index(name) > order.index(page.stem)
            if ahead and (page.stem, name) not in POINTERS_AHEAD:
                later.append(f"{page.stem} names {name}")
    assert later == []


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
    parser = cli._parser()
    unknown: list[str] = []
    for page in PAGES:
        for language, _, lines in blocks(page):
            if language not in LABEL:
                continue
            for line in lines:
                if not line.startswith("cm "):
                    continue
                command = re.split(r"\s[|>]\s", line)[0]
                argv = [re.sub(r"<[^>]+>", "1", word) for word in command.split()[1:]]
                try:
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


@pytest.mark.parametrize("page", HOW_TOS, ids=lambda p: p.name)
def test_every_how_to_has_its_prerequisites_steps_check_and_failures(page: Path) -> None:
    text = page.read_text()
    for heading in ("## Prerequisites", "## Steps", "## Check", "## Failures"):
        assert heading in text, f"{page.name} has no {heading}"
    order = [text.index(h) for h in ("## Prerequisites", "## Steps", "## Check", "## Failures")]
    assert order == sorted(order), f"{page.name} has its sections out of order"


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
    named = set(pattern.findall((DOCS / "Reference" / "Placeholders.md").read_text()))
    unnamed = sorted(
        {
            f"{relative(page)}: {found}"
            for page in PAGES
            for found in pattern.findall(page.read_text())
            if found not in named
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


def test_the_gate_page_installs_and_runs_the_kit_as_the_template_does() -> None:
    from cmkit.pipeline import template

    page = DOCS / "Administration" / "Deployment-Gate.md"
    differing: list[str] = []
    agents: list[str] = []
    for language, above, yaml in blocks(page):
        if language != "yaml":
            continue
        agent = "windows" if "Windows" in above else "linux"
        agents.append(agent)
        printed = [line.strip() for line in template.render(agent).splitlines()]
        differing += [
            f"{agent}: {line}"
            for line in yaml
            if line
            and not line.startswith("condition:")
            and line.replace(" --stop", "", 1) not in printed
        ]
    assert sorted(set(agents)) == ["linux", "windows"]
    assert differing == []


def test_no_page_uses_bold() -> None:
    assert [relative(page) for page in PAGES if "**" in page.read_text()] == []


def test_each_step_of_the_walk_is_a_page_listed_on_its_section_page_in_order() -> None:
    from cmkit.record import walk

    tasks = (DOCS / "Tasks.md").read_text().split("## First Use")[1]
    listed = re.findall(r"^\| \[([^\]]+)\]\(Tasks/([^)]+\.md)\)", tasks, re.M)
    administration = (DOCS / "Administration.md").read_text()
    set_up = re.findall(r"^\| \[([^\]]+)\]\(Administration/([^)]+\.md)\)", administration, re.M)
    for step in walk.STEPS:
        assert step.section in ("Tasks", "Administration"), step.page
        pages = listed if step.section == "Tasks" else set_up
        assert (step.page, step.file) in pages, step.page
        assert (DOCS / step.section / step.file).is_file()
    order = [title for title, _ in listed]
    tasks_steps = [s.page for s in walk.STEPS if s.section == "Tasks" and s.page not in FIRST_USE]
    assert tasks_steps == sorted(tasks_steps, key=order.index)
    setup_order = [title for title, _ in set_up]
    setup_steps = [s.page for s in walk.STEPS if s.section == "Administration"]
    assert setup_steps == sorted(setup_steps, key=setup_order.index)


FIRST_USE = (
    "Load The Work Items",
    "Check A Branch Before Integration Testing",
    "Record The Control Change",
)


def test_the_first_use_steps_follow_the_order_first_use_names_them() -> None:
    from cmkit.record import walk

    index = (DOCS / "Tasks.md").read_text()
    paragraph = index.split("## First Use")[1].split("| Page |")[0]
    named = sorted(FIRST_USE, key=paragraph.index)
    assert [s.page for s in walk.STEPS if s.page in FIRST_USE] == named
    assert [s.key for s in walk.STEPS if s.page in FIRST_USE] == ["S4", "S5", "S6"]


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
    from cmkit.record import manual

    found: dict[str, set[str]] = {}
    for page in PAGES:
        for language, _, lines in blocks(page):
            if language in manual.FILLED:
                for line in lines:
                    for name in re.findall(r"<([a-z][a-z0-9-]*)>", line):
                        found.setdefault(name, set()).add(relative(page))
    return found


def test_the_placeholders_the_settings_file_gives_are_the_ones_the_fill_fills() -> None:
    from cmkit.record import manual

    assert settings_backed() == set(manual.FILLABLE)


def test_every_placeholder_of_a_filled_block_is_a_row_and_every_fillable_one_is_used() -> None:
    from cmkit.record import manual

    page_text = (DOCS / "Reference" / "Placeholders.md").read_text()
    rows = set(re.findall(r"<([a-z][a-z0-9-]*)>", page_text))
    used = filled_block_placeholders()
    assert sorted(set(used) - rows) == []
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


ADMINISTRATION = sorted((DOCS / "Administration").glob("*.md"))
DOMAIN_MARK = re.compile(r"^### .+ \((A|B|A/B)\)$")


def test_each_administration_page_has_steps() -> None:
    assert (
        ADMINISTRATION
        and [relative(page) for page in ADMINISTRATION if "\n## Steps\n" not in page.read_text()]
        == []
    )


def test_each_administration_step_names_the_domains_it_applies_to() -> None:
    unmarked = [
        f"{relative(page)}: {line}"
        for page in ADMINISTRATION
        for line in page.read_text().split("\n## Steps\n")[-1].split("\n## ")[0].splitlines()
        if line.startswith("### ") and not DOMAIN_MARK.match(line)
    ]
    assert unmarked == []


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
