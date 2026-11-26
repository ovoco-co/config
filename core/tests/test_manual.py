from pathlib import Path

import pytest
from kitcore import manual

PAGE = """# Install

PowerShell:

```powershell
cd <kit-folder>
py -m pip install <wheel>
```

Git Bash:

```bash
cd <kit-folder>
```

```text
<kit-folder> stays as written in a text block
```
"""
COMMON = {"kit-folder": "C:\\cm\\kits\\my kit"}
BASH = {"kit-folder": "/c/cm/kits/my kit"}


def test_a_windows_path_is_written_as_git_bash_writes_it() -> None:
    assert manual.posix("C:\\cm\\kits") == "/c/cm/kits"
    assert manual.posix("kits\\cm") == "kits/cm"


def test_the_powershell_values_leave_out_a_linux_path_and_take_the_powershell_lines() -> None:
    common = {"a": "/srv/kit", "b": "C:\\kit", "c": "C:\\old"}
    assert manual.powershell_values(common, {"c": "D:\\new"}) == {"b": "C:\\kit", "c": "D:\\new"}


def test_a_linux_path_a_powershell_block_left_is_named_with_its_powershell_line() -> None:
    common = {"a": "/srv/kit", "b": "/srv/b", "c": "C:\\kit"}
    found = manual.powershell_left(common, {"b": "D:\\b"}, {"a", "b", "c"}, {"a", "b", "c"})
    assert found == {"a": "manual.powershell.a"}


def test_the_page_fill_adds_a_filled_copy_after_each_shell_block_and_leaves_a_text_block() -> None:
    filled, used, left = manual.page(PAGE, COMMON, BASH)
    assert used == {"kit-folder"}
    assert left == {"wheel"}
    assert 'cd "C:\\cm\\kits\\my kit"' in filled
    assert 'cd "/c/cm/kits/my kit"' in filled
    assert "<kit-folder> stays as written in a text block" in filled
    assert manual.blocks(filled) == 2


def test_a_filled_word_with_a_space_first_on_a_powershell_line_is_called() -> None:
    lines, _, _ = manual.fill(["<tool> --help"], {"tool": "C:\\my tools\\cm.exe"}, "powershell")
    assert lines == ['& "C:\\my tools\\cm.exe" --help']


def test_a_backslash_in_a_bash_word_is_quoted() -> None:
    lines, _, _ = manual.fill(["cd <folder>;"], {"folder": "C:\\cm"}, "bash")
    assert lines == ['cd "C:\\cm";']


def test_a_word_already_quoted_is_filled_as_it_stands() -> None:
    lines, _, _ = manual.fill(['cd "<folder>"'], {"folder": "C:\\my kit"}, "powershell")
    assert lines == ['cd "C:\\my kit"']


def test_the_powershell_block_takes_the_powershell_values_where_given() -> None:
    filled, _, _ = manual.page(PAGE, COMMON, BASH, {"kit-folder": "D:\\kit"})
    assert "cd D:\\kit" in filled


def test_a_toml_block_gets_forward_slashes_and_a_yaml_block_no_windows_path() -> None:
    page = (
        '```toml\nfolder = "<kit-folder>"\n```\n\n'
        "```yaml\npool: <pool>\nfolder: <kit-folder>\n```\n"
    )
    filled, used, left = manual.page(page, {"kit-folder": "C:\\kit", "pool": "Windows"}, {})
    assert 'folder = "C:/kit"' in filled
    assert "pool: Windows" in filled
    assert left == {"kit-folder"}
    assert used == {"kit-folder", "pool"}


def test_a_page_filled_before_is_filled_again_from_its_generic_lines() -> None:
    once, _, _ = manual.page(PAGE, COMMON, BASH)
    twice, _, _ = manual.page(once, {"kit-folder": "D:\\kit"}, {"kit-folder": "/d/kit"})
    assert manual.blocks(twice) == 2
    assert "my kit" not in twice


def test_an_unclosed_block_at_the_end_of_a_page_is_kept() -> None:
    filled, used, _ = manual.page("```text\nopen", {}, {})
    assert filled == "```text\nopen"
    assert used == set()


def test_the_report_names_each_count_and_what_was_left() -> None:
    report = manual.Report(
        Path("out"),
        pages=1,
        filled=2,
        unused=["spare"],
        fillable={"project": "work_tracking.project"},
        several={"group": "policies.group, which has A and B"},
        powershell_left={"home": "manual.powershell.home"},
        left=["wheel"],
    )
    assert report.flagged()
    assert manual.lines_of(report) == [
        "Manual filled: 1 page, 2 blocks with your values",
        "Values unused: spare",
        "A settings line would fill: project (work_tracking.project)",
        "Lines with several entries: policies.group, which has A and B",
        "For the PowerShell blocks: home (manual.powershell.home)",
        "The reader's: wheel",
        f"Folder: {Path('out')}",
    ]


def test_a_fill_with_no_settings_file_says_so_first() -> None:
    report = manual.Report(Path("out"), pages=2, filled=1, unstarted=Path("ws"))
    lines = manual.lines_of(report)
    assert not report.flagged()
    assert lines[0] == f"No settings file in {Path('ws')}; filled from the default folder layout"
    assert lines[1] == "Manual filled: 2 pages, 1 block with your values"
    assert lines[2:7] == [
        "Values unused: none",
        "A settings line would fill: none",
        "Lines with several entries: none",
        "For the PowerShell blocks: none",
        "The reader's: none",
    ]


@pytest.mark.parametrize("language", ["powershell", "bash"])
def test_a_block_with_no_known_placeholder_gets_no_copy(language: str) -> None:
    page = f"```{language}\ncd <unknown>\n```"
    filled, used, left = manual.page(page, {}, {})
    assert filled == page
    assert (used, left) == (set(), {"unknown"})
