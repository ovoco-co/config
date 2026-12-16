"""An in-memory ExcerptMarks, for unit tests of the excerpt commands."""

from copy import deepcopy

from cmkit.database.excerpt_marks import ExcerptMark


class FakeExcerptMarks:
    """Marks kept by collection, change and component, the component in any capitals."""

    def __init__(self) -> None:
        self.held: dict[tuple[str, int, str], ExcerptMark] = {}

    def on_change(self, collection: str, change_id: int) -> list[ExcerptMark]:
        mine = (collection.casefold(), change_id)
        return [deepcopy(m) for k, m in sorted(self.held.items()) if k[:2] == mine]

    def put(self, mark: ExcerptMark) -> None:
        key = (mark.collection.casefold(), mark.change_id, mark.component.casefold())
        self.held[key] = deepcopy(mark)

    def remove(self, collection: str, change_id: int, component: str) -> bool:
        key = (collection.casefold(), change_id, component.casefold())
        return self.held.pop(key, None) is not None
