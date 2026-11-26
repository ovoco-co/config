"""The skips a pytest step reports, checked against the tests the repository allows to skip."""


def skip_problem(skips: list[dict[str, str]], allowed: dict[str, str], exit_code: int) -> str:
    """Return the one-line reason a pytest step's skips or collection fail it, or nothing."""
    if exit_code == 5:  # pytest's code for a run that collected no test
        return "no tests collected"
    for skip in skips:
        if skip["node"] not in allowed:
            return f"{skip['node']} skipped: {skip['reason']}, not in allowed-skips"
    return ""
