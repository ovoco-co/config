"""A store loaded from the fixtures, for the status tests."""

from pathlib import Path
from typing import Any

from cmkit import settings as settings_module
from cmkit.record import load_code, load_work_items
from cmkit.release import load_tags
from cmkit.store import store
from tests.fakes import FakeReader

# Two commits on line-a, the integration branch of the other code repository History.
SECOND = [
    {
        "commitId": str(n) * 40,
        "author": {"name": "Mara Vey", "date": f"2019-05-0{n}T10:00:00Z"},
        "committer": {"name": "Mara Vey", "date": f"2019-05-0{n}T10:00:00Z"},
        "comment": f"r{n}",
        "parents": [],
    }
    for n in (2, 1)
]

WORKSPACE = (
    '[workspace]\nname = "Demo"\nnetwork = "north"\n'
    '[work_tracking]\ncollection = "http://server/DefaultCollection"\nproject = "Example-Project"\n'
    '[code]\nrepository = "Example-Project"\nintegration_branch = "DevMaster"\n'
)


TYPES = (
    '[release.types]\n"Engineering" = "Release-.*-ER-B[0-9]+"\n"Post" = "Release-.*-FR-B[0-9]+"\n'
)
FR = "Release-1.0.0-FR-B2"
ER = "Release-1.0.0-ER-B1"


def loaded(
    folder: Path,
    votes: dict[str, list[dict[str, object]]] | None = None,
    code: bool = True,
    tags: bool = False,
    workspace: str = WORKSPACE,
    repositories: dict[str, dict[str, Any]] | None = None,
) -> settings_module.Settings:
    """Create a store in the folder and load the fixtures, with the votes and repositories given,
    with each other code repository's answers keyed by its name.
    """
    (folder / "settings.toml").write_text(workspace, encoding="utf-8")
    store.create(folder)
    settings = settings_module.load(folder)
    reader = FakeReader()
    reader.code_votes.update(votes or {})
    reader.repositories.update(repositories or {})
    load_work_items.load(settings, reader, folder, dry_run=False)
    if code:
        load_code.load(settings, reader, folder, dry_run=False)
    if tags:
        load_tags.load(settings, reader, folder, dry_run=False)
    return settings


def set_moment(folder: Path, loader: str, finished: str) -> None:
    """Set the finish time of the loader's runs, so days can be counted in a test."""
    with store.connect(folder) as db:
        db.execute("UPDATE load_run SET finished = ? WHERE loader = ?", (finished, loader))


def stray_commit(folder: Path, commit_id: str, branch: str, repository: str = "Gone") -> None:
    """Insert a commit row stored on the branch under another repository's name."""
    with store.connect(folder) as db:
        db.execute(
            'INSERT INTO "commit" (id, repository, branch) VALUES (?, ?, ?)',
            (commit_id, repository, branch),
        )
        db.commit()


def copy_pull_request(folder: Path, source_id: int, new_id: int, **columns: object) -> None:
    """Copy a pull request row and its work item links under another id, with the columns given."""
    changed: dict[str, object] = {**columns, "id": new_id}
    with store.connect(folder) as db:
        names = [r[1] for r in db.execute("PRAGMA table_info(pull_request)")]
        chosen = ", ".join("?" if n in changed else f'"{n}"' for n in names)
        values = [changed[n] for n in names if n in changed]
        db.execute(
            f"INSERT INTO pull_request SELECT {chosen} FROM pull_request WHERE id = ?",
            (*values, source_id),
        )
        db.execute(
            "INSERT INTO pull_request_work_item SELECT ?, work_item_id"
            " FROM pull_request_work_item WHERE pull_request_id = ?",
            (new_id, source_id),
        )
        db.commit()
