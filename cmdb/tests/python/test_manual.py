"""Checks the manual against the command: its index, links, commands, and page layout."""

import argparse
import json
import re
from pathlib import Path

import pytest

from cmdbkit import cli

DOCS = Path(__file__).resolve().parents[2] / "docs"
PAGES = sorted(DOCS.rglob("*.md"))
HOME = DOCS / "Manual.md"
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
# The parts whose work is in cm-kit's manual: a part page alone, with no page under it.
IN_CM_KIT = ("Installation", "Configuration", "Maintenance")
LINK = re.compile(r"\[[^\]]+\]\(([^)#]+\.md)(?:#[^)]*)?\)")
FENCE = re.compile(r"^\s*```(\w*)\s*$")
LABEL = {"powershell": "PowerShell:", "bash": "Git Bash:"}
CHAPTERS = sorted((DOCS / "User-Guide").glob("*.md"))


def headings(page: Path) -> list[str]:
    """Return each heading line of a page, outside its fenced blocks."""
    found: list[str] = []
    fenced = False
    for line in page.read_text().splitlines():
        if FENCE.match(line):
            fenced = not fenced
        elif not fenced and line.startswith("#"):
            found.append(line)
    return found


def relative(page: Path) -> str:
    return str(page.relative_to(DOCS))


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


def leaves(parser: argparse.ArgumentParser, prefix: str = "cm cmdb") -> list[tuple[str, list[str]]]:
    """Return each command with the options it takes."""
    found: list[tuple[str, list[str]]] = []
    groups = [a for a in parser._actions if isinstance(a, argparse._SubParsersAction)]
    options = [o for a in parser._actions for o in a.option_strings if o.startswith("--")]
    if not groups or prefix == "cm cmdb cutover":
        found.append((prefix, [o for o in options if o != "--help"]))
    for group in groups:
        for name, child in group.choices.items():
            found += leaves(child, f"{prefix} {name}")
    return found


COMMANDS = [(name, options) for name, options in leaves(cli.parser()) if name != "cm cmdb"]


def test_the_home_page_links_every_section_page() -> None:
    assert {s.resolve() for s in SECTIONS} <= links(HOME)


def test_the_kit_s_index_links_the_manual() -> None:
    index = DOCS.parent / "README.md"
    assert HOME.resolve() in links(index)


def test_every_page_is_listed_on_its_section_page() -> None:
    missing = [
        relative(page)
        for section in SECTIONS
        for page in sorted((DOCS / section.stem).glob("*.md"))
        if page.resolve() not in links(section)
    ]
    assert missing == []


def test_the_parts_are_the_seven_of_the_manuals_and_no_other_folder_has_a_page() -> None:
    assert sorted(p.stem for p in DOCS.glob("*.md")) == sorted([*PARTS, "Manual"])
    folders = sorted(p.name for p in DOCS.iterdir() if p.is_dir())
    assert folders == ["Introduction", "Reference", "User-Guide"]


@pytest.mark.parametrize("part", IN_CM_KIT)
def test_a_part_cm_kits_manual_does_names_that_manual_and_gives_no_command(part: str) -> None:
    page = DOCS / f"{part}.md"
    assert "cm-kit's manual" in page.read_text()
    assert blocks(page) == []
    assert not (DOCS / part).exists()


def test_every_file_is_named_for_its_title() -> None:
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


def test_every_cmdb_command_in_a_command_block_is_one_the_command_has() -> None:
    parser = cli.parser()
    unknown: list[str] = []
    for page in PAGES:
        for language, _, lines in blocks(page):
            for line in (x for x in lines if language in LABEL and x.startswith("cm cmdb ")):
                argv = [re.sub(r"<[^>]+>", "1", word) for word in line.split()[2:]]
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


def test_a_command_is_in_a_shell_block_and_no_other() -> None:
    plain = [
        f"{relative(page)}: {line}"
        for page in PAGES
        for language, _, lines in blocks(page)
        if language not in LABEL
        for line in lines
        if line.startswith("cm cmdb ")
    ]
    assert plain == []


@pytest.mark.parametrize("page", CHAPTERS, ids=lambda p: p.name)
def test_a_chapter_opens_with_before_you_begin_and_ends_with_troubleshooting(page: Path) -> None:
    second = [h for h in headings(page) if h.startswith("## ")]
    assert second[0] == "## Before You Begin"
    assert second[-1] == "## Troubleshooting"
    assert len(second) == len(set(second)), "a section's heading is on the chapter twice"
    table = page.read_text().split("\n## Troubleshooting\n")[1]
    assert "| Message | Cause | Fix |" in table


def test_no_page_has_a_heading_of_the_task_page_form_or_a_domain_mark() -> None:
    old = ("## Prerequisites", "## Steps", "## Failures", "## Check")
    wrong = [
        f"{relative(page)}: {heading}"
        for page in PAGES
        for heading in headings(page)
        if heading in old or heading.endswith(("(A)", "(B)", "(A/B)"))
    ]
    assert wrong == []


def test_no_step_is_numbered_or_pointed_at_by_its_number() -> None:
    numbered = [
        f"{relative(page)}: {found.group(0).strip()}"
        for page in PAGES
        for found in re.finditer(r"(?m)^ *[0-9]+[.)] +\S|\b[Ss]teps? \d+", page.read_text())
    ]
    assert numbered == []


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


COMMANDS_PAGE = DOCS / "Reference" / "Commands.md"


def sections(page: Path) -> dict[str, list[str]]:
    """Return the lines under each heading of a page, by the heading without its marks."""
    found: dict[str, list[str]] = {"": []}
    name = ""
    for line in page.read_text().splitlines():
        if line.startswith("#"):
            name = line.lstrip("#").strip().strip("`")
            found[name] = []
        else:
            found[name].append(line)
    return found


def prose(lines: list[str]) -> list[str]:
    """Return the lines outside the blocks, each list item without its term."""
    out: list[str] = []
    inside = False
    for line in lines:
        if FENCE.match(line):
            inside = not inside
        elif not inside and line.strip():
            out.append(re.sub(r"^- (`[^`]+`|[0-9]+): ", "", line.strip()))
    return out


def test_the_commands_page_gives_each_command_a_heading_with_its_options_and_codes() -> None:
    found = sections(COMMANDS_PAGE)
    wrong: list[str] = []
    for name, options in COMMANDS:
        lines = found.get(name)
        if lines is None:
            wrong.append(f"{name}: no heading")
            continue
        runs = " ".join(line for line in lines if line.strip().startswith(name))
        wrong += [f"{name} {o}: in no block" for o in options if f"{o}" not in runs]
        wrong += [
            f"{name} {o}: not listed"
            for o in options
            if not any(line.startswith(f"- `{o}") for line in lines)
        ]
        if "Exit codes:" not in lines or not any(line.startswith("- 0: ") for line in lines):
            wrong.append(f"{name}: no exit codes")
    wrong += [o for o in ("--workspace", "--json") if f"`{o}" not in COMMANDS_PAGE.read_text()]
    assert wrong == []


def test_the_commands_page_has_no_table_of_commands() -> None:
    rows = [line for line in COMMANDS_PAGE.read_text().splitlines() if line.startswith("| `cmdb")]
    assert rows == []


def test_no_sentence_on_the_commands_page_opens_with_with_or_when() -> None:
    lines = prose(COMMANDS_PAGE.read_text().splitlines())
    sentences = [s for line in lines for s in re.split(r"(?<=[.:])\s+", line)]
    assert [s for s in sentences if re.match(r"(?i)(with|when)\b", s)] == []


def test_the_reports_page_says_what_every_command_prints() -> None:
    page = (DOCS / "Reference" / "Reports.md").read_text()
    assert [name for name, _ in COMMANDS if f"`{name}" not in page] == []


# The commands whose steps are in cm-kit's manual, which the part pages name.
STEPS_IN_CM_KIT = {
    "cm cmdb start",
    "cm cmdb resume",
    "cm cmdb restart",
    "cm cmdb manual",
    "cm cmdb rebuild",
    "cm cmdb records move",
    "cm cmdb model upgrade",
    "cm cmdb tables plan",
    "cm cmdb tables script",
    "cm cmdb tables apply",
}


def test_every_command_is_run_in_a_chapter_or_has_its_steps_in_cm_kits_manual() -> None:
    chapters = "".join(page.read_text() for page in CHAPTERS)
    missing = [name for name, _ in COMMANDS if name not in chapters]
    assert sorted(missing) == sorted(STEPS_IN_CM_KIT & set(missing))
    parts = "".join((DOCS / f"{part}.md").read_text() for part in ("User-Guide", *IN_CM_KIT))
    assert [name for name in sorted(STEPS_IN_CM_KIT) if f"`{name}`" not in parts] == []


def test_no_page_uses_bold() -> None:
    assert [relative(page) for page in PAGES if "**" in page.read_text()] == []


COLLECTION = DOCS / "User-Guide" / "Record-Collection.md"
TERMINAL_LINES = ("Activate.ps1", "bin/activate", "CMDB_PASSWORD")
TERMINAL_FAILURES = ("`No settings file", "is not set`", "`cmdb` is not recognized")


def test_each_chapter_names_the_terminal_once_under_before_you_begin() -> None:
    bare = [
        page.name
        for page in CHAPTERS
        if "New Terminal on Workspaces" not in "\n".join(sections(page)["Before You Begin"])
    ]
    assert bare == []


def test_the_terminal_s_commands_and_failures_are_left_to_cm_kits_manual() -> None:
    found = [
        f"{relative(page)}: {line}"
        for page in PAGES
        for language, _, lines in blocks(page)
        if language in LABEL
        for line in lines
        if any(word in line for word in TERMINAL_LINES)
    ]
    found += [
        f"{relative(page)}: {word}"
        for page in PAGES
        for line in page.read_text().splitlines()
        if line.startswith("| ")
        for word in TERMINAL_FAILURES
        if word in line.split(" | ")[0]
    ]
    assert found == []


def test_the_codex_prompts_are_on_one_page_to_paste_as_they_stand() -> None:
    prompts = [
        (page, lines)
        for page in PAGES
        for language, _, lines in blocks(page)
        if language == "text" and any("trial\\mapping.md" in line for line in lines)
    ]
    assert {page.name for page, _ in prompts} == {COLLECTION.name}
    text = " ".join(line for _, lines in prompts for line in lines)
    assert "trial\\files" in text
    assert re.findall(r"<[a-z][a-z -]*>", text) == []
    assert re.findall(r"\b(I|me|my)\b", text) == []


def test_schema_fit_sends_its_codex_route_to_record_drafts_and_back() -> None:
    lines = sections(COLLECTION)["Trial Records With Codex"]
    text = "\n".join(lines)
    assert "Record Drafts" in text and "Trial Check" in text


def test_every_example_record_of_everyday_records_passes_the_records_check() -> None:
    import json

    from cmdbkit import model
    from cmdbkit.records import check, files

    page = (DOCS / "Introduction" / "Everyday-Records.md").read_text()
    examples: dict[str, list[dict[str, object]]] = {}
    for file, block in re.findall(r"`([a-z-]+\.json)`:\n\n```json\n(.*?)```", page, re.DOTALL):
        examples.setdefault(file, []).extend(json.loads(block))
    assert len(examples) >= 10
    kit = DOCS.parent / "schema" / "uaf"
    found_model = model.load(kit)
    found = files.read(found_model, kit / "data")
    for type_name in found_model.types():
        held = found.records.setdefault(type_name, [])
        names = {r["Name"] for r in held}
        held.extend(r for r in examples.get(files.file_of(type_name), []) if r["Name"] not in names)
    assert [f for f in check.findings(found_model, found)] == []


def test_everyday_records_shows_a_product_baseline_with_its_members_and_board_decision() -> None:
    import json

    lines = sections(DOCS / "Introduction" / "Everyday-Records.md")["Product Baseline"]
    text = "\n".join(lines)
    examples: dict[str, list[dict[str, object]]] = {}
    for file, block in re.findall(r"`([a-z-]+\.json)`:\n\n```json\n(.*?)```", text, re.DOTALL):
        examples.setdefault(file, []).extend(json.loads(block))
    baseline = examples["baseline.json"][0]
    decision = examples["board-decision.json"][0]
    assert baseline["baselineType"] == "Product"
    assert baseline["componentInstances"] and baseline["documents"]
    assert baseline["boardDecision"] == decision["Name"]
    assert decision["changeReference"] and decision["changeClass"]
    assert "platform" not in text.lower()


def test_every_example_record_of_the_library_section_passes_the_records_check() -> None:
    import json

    from cmdbkit import model
    from cmdbkit.records import check, files

    page = (DOCS / "User-Guide" / "Records.md").read_text()
    examples: dict[str, list[dict[str, object]]] = {}
    for file, block in re.findall(r"`([a-z-]+\.json)`:\n\n```json\n(.*?)```", page, re.DOTALL):
        examples.setdefault(file, []).extend(json.loads(block))
    assert {
        "library-item.json",
        "library-receipt.json",
        "library-transaction.json",
        "distribution.json",
    } <= set(examples)
    kit = DOCS.parent / "schema" / "uaf"
    found_model = model.load(kit)
    found = files.read(found_model, kit / "data")
    for type_name in found_model.types():
        held = found.records.setdefault(type_name, [])
        names = {r["Name"] for r in held}
        held.extend(r for r in examples.get(files.file_of(type_name), []) if r["Name"] not in names)
    assert [f for f in check.findings(found_model, found)] == []


def test_the_record_types_page_lists_every_type_under_its_area_with_its_uaf_basis() -> None:
    import json

    kit = DOCS.parent / "schema" / "uaf"
    structure = json.loads((kit / "schema-structure.json").read_text())
    parent = {t["name"]: t.get("parent") for t in structure}

    def area_of(name: str) -> str:
        while parent.get(name) is not None:
            name = str(parent[name])
        return name

    page = (DOCS / "Reference" / "Record-Types.md").read_text()
    sections = {s.split("\n", 1)[0]: s for s in page.split("\n## ")[1:]}
    missing = []
    for entry in structure:
        name = entry["name"]
        if entry.get("parent") is None:
            continue
        rows = [
            r for r in sections.get(area_of(name), "").splitlines() if r.startswith(f"| {name} |")
        ]
        if not rows or (area_of(name) != "Lookup Types" and rows[0].rstrip(" |").endswith("|")):
            missing.append(name)
    assert missing == []


def test_the_record_types_page_names_only_uaf_names_the_sources_define() -> None:
    import json

    names_file = Path(__file__).parents[2] / "schema" / "uaf" / "uaf-names.json"
    names = json.loads(names_file.read_text())
    known = set(names["elements"]) | set(names["enumerations"]) | set(names["measurements"])
    known |= set(names["part_2"])
    page = (DOCS / "Reference" / "Record-Types.md").read_text()
    unknown = []
    for row in page.splitlines():
        cells = [c.strip() for c in row.strip("|").split("|")]
        if len(cells) == 3 and cells[0] not in ("Type", "---"):
            words = re.findall(r"\b[A-Z][a-z]+(?:[A-Z][a-z]*)+\b", cells[2])
            unknown += [f"{cells[0]}: {w}" for w in words if w not in known]
    assert unknown == []


def test_each_team_s_section_lists_the_types_its_team_keeps() -> None:
    from cmdbkit import model as model_module
    from cmdbkit.workbooks import teams as teams_module

    kept = teams_module.load(model_module.load(DOCS.parent / "schema" / "uaf"))
    text = COLLECTION.read_text().split("\n## Team Records\n")[1].split("\n## ")[0]
    by_team = {part.split("\n", 1)[0]: part for part in text.split("\n### ")[1:]}
    wrong = []
    for team in kept.teams():
        section = by_team.get(team.replace(" and ", " And "), "")
        listed = [item.rstrip(".") for item in re.findall(r"^- (.+)$", section, re.M)]
        if not set(kept.types_of(team)) <= set(listed):
            wrong.append(team)
    assert wrong == []


def test_each_step_of_the_walk_is_a_heading_of_its_page_or_is_in_cm_kits_manual() -> None:
    from cmdbkit import walk, walk_commands

    steps = [step for step, _ in walk.folder_steps(walk.Seen(Path(".")))]
    steps += [walk_commands.BUILD, walk_commands.LOAD]
    assert {step.manual for step in steps} == {"", "cm-kit"}
    wrong = []
    for step in steps:
        if step.manual == "cm-kit":
            named = "".join((DOCS / f"{part}.md").read_text() for part in IN_CM_KIT)
            if f"{step.page}, under {step.section}" not in named:
                wrong.append(f"{step.page}, {step.section}: on no part page")
            continue
        page = DOCS / "User-Guide" / (step.page.replace(" ", "-") + ".md")
        found = headings(page) if page.is_file() else []
        tasks = [at for at, h in enumerate(found) if h.lstrip("#").strip() == step.task]
        if not tasks:
            wrong.append(f"{step.page}: no heading {step.task}")
            continue
        level = len(found[tasks[0]].split()[0])
        under = []
        for heading in found[tasks[0] + 1 :]:
            if len(heading.split()[0]) <= level:
                break
            under.append(heading.lstrip("#").strip())
        if step.section not in under:
            wrong.append(f"{step.page}, {step.task}: no heading {step.section}")
    assert wrong == []


def test_the_wave_plan_brings_each_record_type_in_once_after_the_records_it_needs() -> None:
    from cmdbkit import model as model_module
    from cmdbkit.workbooks import teams as teams_module

    found = model_module.load(DOCS.parent / "schema" / "uaf")
    kept = teams_module.load(found)
    plan = COLLECTION.read_text().split("\n### Wave Plan\n")[1].split("\n### ")[0]
    wave_of: dict[str, int] = {}
    twice = []
    for number, part in enumerate(plan.split("\n#### ")[1:]):
        for name in re.findall(r"^- (.+)\.$", part, re.M):
            if name in wave_of:
                twice.append(name)
            wave_of[name] = number
    records = {t for t in found.types() if not kept.is_lookup(t)}
    assert twice == []
    assert set(wave_of) == records
    late = []
    attributes = json.loads((DOCS.parent / "schema" / "uaf" / "schema-attributes.json").read_text())
    for name in records:
        for attribute, about in attributes.get(name, {}).items():
            if not isinstance(about, dict) or about.get("type") != 1 or not about.get("required"):
                continue
            named = about.get("referenceType")
            named = [named] if isinstance(named, str) else named or []
            earlier = [wave_of[n] for n in named if n in wave_of and n != name]
            if earlier and min(earlier) > wave_of[name]:
                late.append(f"{name} {attribute}")
    assert late == []
