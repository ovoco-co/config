"""The `cm cmdb wave` commands: draw a wave's sample, and record the sample once checked."""

import random
import zipfile
from datetime import date
from pathlib import Path
from typing import Any
from xml.etree.ElementTree import ParseError

from kitcore.messages import message_of

from cmdbkit import model, settings, wave
from cmdbkit.records import check, files
from cmdbkit.report import FOUND, OK, show
from cmdbkit.sources import cited, text
from cmdbkit.workbooks import teams, xlsx
from cmdbkit.workbooks.commands import named_types, plural, sources_of

ASSESSMENT, ASSESSMENT_TYPE = "Assessment", "Assessment Type"


def wave_types(
    found_model: model.Model, team: str | None, names: list[str] | None, name: str | None = None
) -> tuple[str, list[str]]:
    """Return the wave's name and its types: the types named, or the team's but its lists."""
    if names:
        return name or ", ".join(names), named_types(found_model, names)
    found_teams = teams.load(found_model)
    types = [t for t in found_teams.types_of(str(team)) if not found_teams.is_lookup(t)]
    if not types:
        raise settings.Refused(f"{team} keeps no type; run cm cmdb workbooks teams")
    return name or str(team), types


def gate_name_fits(label: str, named: bool) -> None:
    """Refuse a wave's name that would make its Assessment's Name too long for the CM tables."""
    if len(f"{wave.GATE} {label} {date.today().isoformat()}") > check.LIMIT:
        shorter = "a shorter --name" if named else "--name"
        raise settings.Refused(
            f"The wave's name makes its Assessment's Name longer than {check.LIMIT} "
            f"characters; name the wave with {shorter}"
        )


def draw_sample(
    found: settings.Settings,
    team: str | None,
    names: list[str] | None,
    name: str | None,
    out: Path,
    source: Path | None,
    limit: float,
    confidence: float,
    seed: int | None,
    as_json: bool,
) -> int:
    """Write a wave's sample as a workbook for the CM Lead to check against the sources."""
    if out.exists():
        raise settings.Refused(f"{out} exists; name a new file")
    if not 0 < limit < 100 or not 0 < confidence < 100:
        raise settings.Refused("--limit and --confidence are percents between 0 and 100")
    found_model = model.load(found.model_folder)
    label, types = wave_types(found_model, team, names, name)
    gate_name_fits(label, bool(name))
    folder = source or found.data_folder
    records = (
        files.read_over(found_model, source, found.data_folder)
        if source
        else files.read(found_model, found.data_folder)
    ).records
    the_wave = [(t, r) for t in types for r in records.get(t, []) if r.get("Name")]
    if not the_wave:
        raise settings.Refused(f"The wave {label} has no records in {folder}")
    size = wave.size_of(len(the_wave), limit, confidence)
    used = seed if seed is not None else random.SystemRandom().randrange(1, 10**6)
    picked = wave.drawn(the_wave, size, used)
    sources = {t: sources_of(source, found.data_folder, t) for t in types}
    texts_folder = folder.parent / text.FOLDER
    texts = cited.Texts.of(texts_folder) if texts_folder.is_dir() else None
    lines = (lambda s: cited.line_texts(texts, s)) if texts else None
    sample = wave.sample_sheet(picked, sources, lines)
    facts = wave.wave_sheet([label, len(the_wave), size, used, limit, confidence])
    xlsx.write(out, [sample, facts, wave.drawn_sheet(sample)])
    result = {
        "file": str(out),
        "wave": label,
        "records": len(the_wave),
        "sample": size,
        "seed": used,
    }
    show(
        as_json,
        result,
        [
            f"The wave {label} has {plural(len(the_wave), 'record')}; check {size}, "
            f"drawn with seed {used}",
            f"Wrote {out}",
        ],
    )
    return OK


def check_sample(found: settings.Settings, path: Path, into: Path | None, as_json: bool) -> int:
    """Record a checked sample as an Assessment, and print whether the wave passes."""
    try:
        sheets = {s.name: s for s in xlsx.read(path)}
    except (zipfile.BadZipFile, KeyError, ParseError, ValueError, OSError) as error:
        raise settings.Refused(
            f"{path}: not a workbook the kit can read ({message_of(error)})"
        ) from error
    if wave.SAMPLE not in sheets or wave.WAVE not in sheets:
        raise settings.Refused(f"{path}: no {wave.SAMPLE} and {wave.WAVE} sheets; not a sample")
    found_model = model.load(found.model_folder)
    result_of = wave.checked(sheets)
    if not result_of.values:
        raise settings.Refused(f"{path}: the {wave.SAMPLE} sheet has no row; no value was checked")
    if wave.DRAWN not in sheets:
        seed = result_of.wave.get("Seed", "")
        raise settings.Refused(
            f"{path}: no {wave.DRAWN} sheet; draw the sample again with --seed {seed}"
        )
    faults = [
        f"{verb} {plural(len(rows), 'row')} the sample {drew}: "
        + "; ".join(" ".join(r) for r in rows)
        for verb, drew, rows in zip(
            ("lacks", "has"), ("drew", "did not draw"), wave.compared(sheets), strict=True
        )
        if rows
    ]
    if faults:
        raise settings.Refused(f"{path}: the {wave.SAMPLE} sheet " + ", and ".join(faults))
    folder = into or found.data_folder
    folder.mkdir(parents=True, exist_ok=True)
    current = files.read_over(found_model, folder, found.data_folder).records
    lines: list[str] = []
    kinds = current.get(ASSESSMENT_TYPE, [])
    if not any(str(k.get("Name")).casefold() == wave.GATE.casefold() for k in kinds):
        files.write(
            folder,
            ASSESSMENT_TYPE,
            [*kinds, {"Name": wave.GATE, "description": wave.GATE_NOTE}],
        )
        lines.append(f"Added {wave.GATE} to the {ASSESSMENT_TYPE} list")
    record = wave.assessment(result_of, date.today().isoformat())
    held = [r for r in current.get(ASSESSMENT, []) if r.get("Name") != record["Name"]]
    files.write(folder, ASSESSMENT, [*held, record])
    lines += [
        f"Wrong: {r[0]} {r[1]} {r[2]}: {r[3]!r}" + (f", right value {r[7]!r}" if r[7] else "")
        for r in result_of.wrong
    ]
    verdict = "passes" if result_of.passed() else "does not pass"
    lines.append(
        f"The wave {result_of.wave.get('Wave', '')} {verdict}: "
        f"{plural(result_of.records, 'record')} and {plural(result_of.values, 'value')} "
        f"checked, {len(result_of.wrong)} wrong"
    )
    lines.append(f"Wrote the Assessment {record['Name']} in {folder}")
    output: dict[str, Any] = {
        "passed": result_of.passed(),
        "records": result_of.records,
        "values": result_of.values,
        "wrong": result_of.wrong,
        "assessment": record["Name"],
    }
    show(as_json, output, lines)
    return OK if result_of.passed() else FOUND
