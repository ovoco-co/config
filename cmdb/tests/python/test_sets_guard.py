import json
from datetime import datetime

from cmdbkit.sets import guard
from cmdbkit.sets.manifest import Manifest

NOW = datetime(2026, 10, 14, 22, 0, 0)
WRITE = datetime(2026, 10, 14, 20, 0, 0)
CUTOVER = guard.Cutover("2026-10-14", "Jo", None)


def taken(at: str, database: str = "CM") -> Manifest:
    return Manifest("local", database, "sql01", "SQL_Latin1_General_CP1_CI_AS", at, {})


def refusal(
    cutover: guard.Cutover | None,
    stated: Manifest | None,
    backup: datetime | None = NOW,
    changing: bool = True,
    check: bool = True,
) -> str | None:
    return guard.amend_refusal(
        "CM", cutover, stated, guard.Times(NOW, WRITE, backup), changing, check
    )


def test_the_cutover_reads_from_json_and_text_that_is_not_json_reads_as_the_date() -> None:
    assert guard.cutover_of('{"date": "2026-10-14", "by": "Jo", "note": "Go"}') == guard.Cutover(
        "2026-10-14", "Jo", "Go"
    )
    assert guard.cutover_of("2026-10-14") == guard.Cutover("2026-10-14", None, None)


def test_the_record_statement_writes_date_by_and_note_as_json_with_quotes_doubled() -> None:
    statement = guard.record_statement(guard.Cutover("2026-10-14", "Jo O'Neil", None))
    assert statement.startswith("EXEC sp_addextendedproperty @name = N'cm_cutover', @value = N'")
    value = statement.split("@value = N'")[1].rsplit("';", 1)[0].replace("''", "'")
    assert json.loads(value) == {"date": "2026-10-14", "by": "Jo O'Neil", "note": None, "at": None}
    assert guard.clear_statement() == "EXEC sp_dropextendedproperty @name = N'cm_cutover';"


def test_an_amend_from_another_database_is_refused_naming_both() -> None:
    found = refusal(None, taken("2026-10-14T21:00:00", "CM-Other"))
    assert found is not None and "CM-Other" in found and "CM" in found


def test_past_cutover_an_amend_from_the_data_files_is_refused_naming_the_cutover() -> None:
    found = refusal(CUTOVER, None)
    assert found is not None and "2026-10-14" in found and "Jo" in found


def test_past_cutover_a_set_taken_before_the_day_or_before_the_last_write_is_refused() -> None:
    assert "before the cutover" in str(refusal(CUTOVER, taken("2026-10-13T23:00:00")))
    assert "written after" in str(refusal(CUTOVER, taken("2026-10-14T19:00:00")))
    assert refusal(CUTOVER, taken("2026-10-14T21:00:00")) is None
    assert refusal(None, taken("2026-10-13T23:00:00")) is None


def test_with_no_backup_after_the_last_write_a_changing_amend_is_refused_unless_unchecked() -> None:
    assert "back up" in str(refusal(None, None, backup=None))
    assert "back up" in str(refusal(None, None, backup=datetime(2026, 10, 14, 19, 0, 0)))
    assert refusal(None, None, backup=None, check=False) is None
    assert refusal(None, None, backup=None, changing=False) is None


AT = guard.Cutover("2026-10-14", "Jo", None, "2026-10-14T14:36:00")


def test_the_cutover_keeps_its_time_through_its_property() -> None:
    statement = guard.record_statement(AT)
    value = statement.split("@value = N'")[1].rsplit("';", 1)[0]
    assert guard.cutover_of(value) == AT


def test_past_cutover_a_set_taken_earlier_on_the_cutover_day_is_refused() -> None:
    found = refusal(AT, taken("2026-10-14T14:35:06"), changing=False)
    assert found is not None and "before the cutover" in found


def test_past_cutover_a_set_taken_after_the_cutover_s_time_on_its_day_is_accepted() -> None:
    later = guard.Cutover("2026-10-14", "Jo", None, "2026-10-14T19:00:00")
    assert refusal(later, taken("2026-10-14T21:00:00"), changing=False) is None


def test_a_cutover_recorded_with_no_time_is_compared_by_its_day() -> None:
    assert refusal(CUTOVER, taken("2026-10-14T21:30:00"), changing=False) is None


def test_the_last_write_is_the_later_of_the_rows_and_the_stamp() -> None:
    assert guard.latest(WRITE, NOW) == NOW
    assert guard.latest(NOW, None) == NOW
    assert guard.latest(None, WRITE) == WRITE
    assert guard.latest(None, None) is None


def test_the_stamp_statement_sets_the_last_write_property() -> None:
    statement = guard.stamp_statement()
    assert "cm_last_write" in statement and "SYSUTCDATETIME()" in statement
