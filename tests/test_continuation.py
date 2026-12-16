"""Lists the server pages by continuation token are read to their last page."""

from typing import Any
from urllib.request import Request

import pytest

from cmkit import ado


class Answer:
    """An answer urlopen gives: its body and its headers."""

    def __init__(self, body: bytes, headers: dict[str, str] | None = None) -> None:
        self.body = body
        self.headers = headers or {}

    def __enter__(self) -> "Answer":
        """Open the answer, as urlopen's is opened."""
        return self

    def __exit__(self, *_: object) -> None:
        """Close the answer."""
        return None

    def read(self) -> bytes:
        return self.body


def test_the_pages_are_followed_by_the_header_s_token_then_the_body_s(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    asked: list[str] = []
    answers = [
        Answer(b'{"value": [{"name": "a"}]}', {"x-ms-continuationtoken": "t 1"}),
        Answer(b'{"value": [{"name": "b"}], "continuationToken": "t2"}'),
        Answer(b'{"value": [{"name": "c"}]}'),
    ]

    def urlopen(request: Request, timeout: float) -> Any:
        asked.append(request.full_url)
        return answers.pop(0)

    monkeypatch.setattr(ado, "urlopen", urlopen)
    client = ado.Client("https://ado.example/dc", "t", sleep=lambda _: None)
    assert client.project_names() == ["a", "b", "c"]
    assert "continuationToken" not in asked[0]
    assert asked[1].endswith("&continuationToken=t%201")
    assert asked[2].endswith("&continuationToken=t2")
