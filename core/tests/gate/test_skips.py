from kitcore.gate.skips import skip_problem


def test_no_skips() -> None:
    assert skip_problem([], {}, 0) == ""


SKIP = {"node": "tests/unit/test_record_export.py::test_link", "reason": "needs Developer Mode"}


def test_unlisted_skip() -> None:
    assert skip_problem([SKIP], {}, 0) == (
        "tests/unit/test_record_export.py::test_link skipped: needs Developer Mode, "
        "not in allowed-skips"
    )


def test_allowed_skip() -> None:
    allowed = {SKIP["node"]: "Windows makes a symbolic link only in Developer Mode"}
    assert skip_problem([SKIP], allowed, 0) == ""


def test_no_tests_collected() -> None:
    assert skip_problem([], {}, 5) == "no tests collected"
