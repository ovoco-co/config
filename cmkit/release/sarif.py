"""Scan results counted from a scanner's SARIF file."""

import json
from pathlib import Path
from typing import Any

from cmkit import sheet
from cmkit.errors import Failure

LEVELS = ("error", "warning", "note", "none")
SHOWN = LEVELS[:3]
OPEN = ("underReview", "rejected")


class Refused(Failure):
    """The file cannot be counted; the message says why."""


def reads(path: Path) -> bool:
    """Return whether the file is a JSON document, which a SARIF file is and a sheet is not."""
    if not path.is_file():
        return False
    return path.read_bytes().lstrip(b"\xef\xbb\xbf \t\r\n")[:1] == b"{"


def _level(result: dict[str, Any], rules: list[Any], path: Path) -> str:
    level = result.get("level")
    if level is None:
        index = result.get("ruleIndex")
        rule = rules[index] if isinstance(index, int) and 0 <= index < len(rules) else None
        if rule is None:
            rule = next(
                (r for r in rules if isinstance(r, dict) and r.get("id") == result.get("ruleId")),
                None,
            )
        configured = rule.get("defaultConfiguration") if isinstance(rule, dict) else None
        level = configured.get("level") if isinstance(configured, dict) else None
    level = "warning" if level is None else level
    if level not in LEVELS:
        raise Refused(f"{path} has a result with the level {level}")
    return str(level)


def _counted(result: dict[str, Any]) -> bool:
    if result.get("kind", "fail") != "fail":
        return False
    suppressions = result.get("suppressions") or []
    settled = [s for s in suppressions if isinstance(s, dict) and s.get("status") not in OPEN]
    return not settled


def _day(run: dict[str, Any]) -> str:
    ends = [
        str(i["endTimeUtc"])[:10]
        for i in run.get("invocations") or []
        if isinstance(i, dict) and i.get("endTimeUtc")
    ]
    return max(ends, default="")


def _runs(path: Path) -> list[Any]:
    try:
        body = json.loads(path.read_text(encoding="utf-8-sig"))
    except (ValueError, OSError) as error:
        raise Refused(f"{path} is not a SARIF file") from error
    runs = body.get("runs") if isinstance(body, dict) else None
    if not isinstance(runs, list):
        raise Refused(f"{path} is not a SARIF file")
    if not runs:
        raise Refused(f"{path} has no run")
    return runs


def rows(paths: Path | list[Path], day: str | None) -> list[tuple[int, dict[str, str]]]:
    """Return a row for each tool and level in the files, in the layout of the scans sheet.

    Outcomes: the rows, with the counts of a tool's runs added up, a count of 0 for an error,
    warning, or note level with no result, and a none row only where it has a result; Refused
    for a file that is not SARIF, a run that names no tool or has no results, a level outside
    the format's, and a run with no day when none is given.
    """
    if day is not None and (fault := sheet.bad_day(day)):
        raise Refused(fault)
    names: dict[str, str] = {}
    counts: dict[str, dict[str, int]] = {}
    days: dict[str, str] = {}
    for path in [paths] if isinstance(paths, Path) else paths:
        for number, run in enumerate(_runs(path), start=1):
            tool = run.get("tool") if isinstance(run, dict) else None
            driver = tool.get("driver") if isinstance(tool, dict) else None
            name = str(driver.get("name") or "").strip() if isinstance(driver, dict) else ""
            if not name or not isinstance(driver, dict):
                raise Refused(f"Run {number} of {path} names no tool")
            results = run.get("results")
            if not isinstance(results, list):
                raise Refused(f"Run {number} of {path} has no results; the scan did not finish")
            listed = driver.get("rules")
            rules: list[Any] = listed if isinstance(listed, list) else []
            at = sheet.key(name)
            names.setdefault(at, name)
            tally = counts.setdefault(at, dict.fromkeys(LEVELS, 0))
            for result in results:
                if isinstance(result, dict) and _counted(result):
                    tally[_level(result, rules, path)] += 1
            ended = _day(run)
            if ended and sheet.bad_day(ended):
                raise Refused(f"Run {number} of {path} has the end time {ended}, which is no date")
            found = ended or day
            if not found:
                raise Refused(f"Run {number} of {path} names no end time; add --scanned-on <day>")
            days[at] = max(days.get(at, ""), found)
    built: list[tuple[int, dict[str, str]]] = []
    for at, name in names.items():
        for level in LEVELS:
            if level in SHOWN or counts[at][level]:
                cells = {
                    "Tool": name,
                    "Category": level,
                    "Findings": str(counts[at][level]),
                    "Scanned On": days[at],
                }
                built.append((len(built) + 1, cells))
    return built
