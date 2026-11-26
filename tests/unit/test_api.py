"""The published interface gives the same objects the kit's modules used before."""

from cmkit import api, csvfile, moment, output, report, sheet, table


def test_the_settings_functions_belong_to_the_published_interface() -> None:
    assert api.joined_settings.__module__ == "cmkit.api"
    assert api.each_project.__module__ == "cmkit.api"


def test_the_output_modules_are_the_kit_s_own() -> None:
    assert (api.output, api.sheet, api.table) == (output, sheet, table)


def test_the_load_moment_is_the_one_the_reports_read() -> None:
    assert (api.moment.of, api.moment.days, api.moment.day) == (moment.of, moment.days, moment.day)
    assert api.moment.NoLoad is moment.NoLoad


def test_the_csv_copy_is_the_one_the_reports_write() -> None:
    assert (api.csvfile.write, api.csvfile.stamp) == (csvfile.write, csvfile.stamp)


def test_the_report_rows_are_the_kit_s_one_report() -> None:
    assert api.Report is report.Report
