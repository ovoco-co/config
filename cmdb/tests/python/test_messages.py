from pathlib import Path

import pytest

from cmdbkit import settings
from cmdbkit.workbooks.commands import sheets_of


def test_a_missing_workbook_is_named_by_its_path_as_written(tmp_path: Path) -> None:
    path = tmp_path / "missing.xlsx"
    with pytest.raises(settings.Refused) as raised:
        sheets_of(path)
    assert str(raised.value) == (
        f"{path}: not a workbook the kit can read (No such file or directory: {path})"
    )
