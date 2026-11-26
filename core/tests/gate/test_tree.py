from kitcore.gate.tree import build_output, uncommitted


def test_clean_tree() -> None:
    assert uncommitted("") == []


def test_change_refused() -> None:
    assert uncommitted(" M pyproject.toml\n?? notes.txt\n") == ["pyproject.toml", "notes.txt"]


def test_evidence_ignored() -> None:
    assert uncommitted("?? evidence/20261123-052618/\n M evidence/old/run.txt\n M README.md\n") == [
        "README.md"
    ]


PATTERNS = ("**/*.egg-info", "lab/build")


def test_build_output_reported() -> None:
    listing = "!! platform/cm_kit_platform.egg-info/\n!! cm_kit.egg-info/\n!! lab/build/\n"
    assert build_output(listing, PATTERNS) == [
        "platform/cm_kit_platform.egg-info",
        "cm_kit.egg-info",
        "lab/build",
    ]


def test_other_ignored_not_reported() -> None:
    listing = "!! .venv/\n!! notes/scratch.txt\n!! core/kit_core.egg-info/\n"
    assert build_output(listing, PATTERNS) == ["core/kit_core.egg-info"]
