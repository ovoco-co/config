"""The accounts and group memberships, as files for `cm cmdb exchange people`.

cmdb-kit proposes person records from cm-kit's accounts. It reads them as two CSV files, since
it stands alone and cm-kit, which depends on it, is what writes them. They are written from the
people facts in the CM database, which `cm record load people` keeps.
"""

import csv
import io
from pathlib import Path

from cmdbkit.exchange import accounts

from cmkit.database import records


def _csv(fields: list[str], rows: list[tuple[str, str]]) -> str:
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\r\n")
    writer.writerow(fields)
    writer.writerows(rows)
    return out.getvalue()


def write(out: Path) -> tuple[Path, Path]:
    """Write the account and group member files into a folder, and return their paths."""
    facts = records.current().facts
    out.mkdir(parents=True, exist_ok=True)
    named = sorted(
        (str(r["unique_name"]), str(r["display_name"] or "")) for r in facts.rows("account")
    )
    members = sorted(
        (str(r["group_name"]), str(r["unique_name"])) for r in facts.rows("group_member")
    )
    made = out / accounts.ACCOUNT_FILE, out / accounts.MEMBER_FILE
    made[0].write_text(_csv(accounts.ACCOUNT_FIELDS, named), encoding="utf-8", newline="")
    made[1].write_text(_csv(accounts.MEMBER_FIELDS, members), encoding="utf-8", newline="")
    return made
