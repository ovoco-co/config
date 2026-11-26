"""Checks the rules Codex reads: the kit's AGENTS.md and the one cmdb start writes."""

import argparse
import re
from pathlib import Path

from cmdbkit import cli, start

ROOT = Path(__file__).resolve().parents[2]
KIT_RULES = ROOT / "AGENTS.md"
# a command as cm cmdb names it, or as its alias, cmdb, names it
COMMAND = re.compile(r"`(?:cm )?(cmdb [^`]+)`")


def commands_in(text: str) -> list[str]:
    """Return each command a rules file names in backticks."""
    return COMMAND.findall(text)


def unknown(text: str) -> list[str]:
    """Return the commands whose module or command the cmdb command does not have."""
    found = []
    for command in commands_in(text):
        parser: argparse.ArgumentParser | None = cli.parser()
        for word in command.split()[1:]:
            if word.startswith(("-", "<")) or parser is None:
                break
            groups = [a for a in parser._actions if isinstance(a, argparse._SubParsersAction)]
            if not groups:
                break
            parser = groups[0].choices.get(word)
            if parser is None:
                found.append(command)
    return found


def test_the_kit_s_rules_name_the_command_the_manual_the_workspace_folder_and_each_rule() -> None:
    text = KIT_RULES.read_text(encoding="utf-8")
    for words in (
        "`cm cmdb --help`",
        "docs/Manual.md",
        "docs/User-Guide.md",
        "cm-kit's manual",
        "workspace",
        "Write no program or script",
        "Change no file in this folder",
        "only through the CM Lead's push",
        "docs/User-Guide/Record-Collection.md",
        "under Record Drafts",
        "invalid choice",
        "Upgrades",
    ):
        assert words in text, words
    assert len(KIT_RULES.read_bytes()) < 32 * 1024


def test_the_workspace_folder_s_rules_cover_a_draft_of_any_types_and_the_commands_it_leaves() -> (
    None
):
    text = start.agents_text()
    for words in (
        "a draft of any types",
        "Write nothing under model\\data",
        "Commands You Do Not Run",
        "`cmdb records load`",
        "`cmdb workbooks read`",
        "docs/User-Guide/Record-Collection.md",
        "under Record Drafts",
        "under Schema Fit",
        "lower case with hyphens, such as fielded-capability.json",
        "trial\\data\\provenance",
        "the line numbers of the\n  file's text in trial\\text",
        "`cmdb trial check`",
        "Leave them\n  as they are",
        "in the kit's folder",
        "trial\\mapping.md",
        "write no record and stop",
        "A description says what its own record is",
    ):
        assert words in text, words


def test_the_workspace_folder_s_rules_map_each_folder_and_say_which_an_assistant_writes() -> None:
    text = start.agents_text()
    for words in (
        "## Folders",
        "Every path in these rules is from this folder",
        "the kit's folder",
        "settings.toml",
        "schema-structure.json",
        "files\\                       the source files as they arrived",
        "types.md",
        "outline.md",
        "install-places.md",
        "provenance\\",
        "findings.md",
        "output\\",
        "You write only under trial",
        "stop and ask the CM Lead for the files",
    ):
        assert words in text, words


def test_the_workspace_folder_s_rules_say_what_each_place_and_organization_word_means() -> None:
    text = start.agents_text()
    for words in (
        "## Words",
        "An Actual Organization is who",
        "An Actual Location is a real place",
        "A site is the Actual Location where the product is",
        "A Fielded Capability is one real system at one site",
        "A Platform Role is a kind of system",
        "An Actual Person is one person",
        "is an Actual Responsibility",
        "One name can be two things",
        "Actual Location: North Site",
    ):
        assert words in text, words


def test_each_command_a_rules_file_names_is_one_the_command_has() -> None:
    kit = KIT_RULES.read_text(encoding="utf-8")
    folder_rules = start.agents_text()
    assert commands_in(kit) and commands_in(folder_rules)
    assert unknown(kit) == [] and unknown(folder_rules) == []
    assert unknown("`cmdb records lode`") == ["cmdb records lode"]
    assert unknown("`cm cmdb records lode`") == ["cmdb records lode"]
