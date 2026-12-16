"""The one request path: Retry-After, backoff, the ceiling, and the waits it reports."""

import io
import urllib.error
from collections.abc import Iterator
from email.message import Message
from typing import Any

import pytest

from cmkit import ado, waits


class Answer:
    """An answer urlopen gives: its body and its headers."""

    def __init__(self, body: bytes = b"{}", headers: dict[str, str] | None = None) -> None:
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


def refused(code: int, after: str | None = None) -> urllib.error.HTTPError:
    headers = Message()
    if after is not None:
        headers["Retry-After"] = after
    return urllib.error.HTTPError("https://x", code, "no", headers, io.BytesIO(b"{}"))


class Clock:
    """A clock that moves only when the client sleeps."""

    def __init__(self) -> None:
        self.now = 0.0
        self.slept: list[float] = []

    def time(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.slept.append(seconds)
        self.now += seconds


@pytest.fixture
def clock() -> Clock:
    return Clock()


@pytest.fixture(autouse=True)
def no_waits_kept() -> Iterator[None]:
    waits.WAITED.clear()
    yield
    waits.WAITED.clear()


def _client(clock: Clock, answers: list[Any], monkeypatch: pytest.MonkeyPatch) -> ado.Client:
    queue = list(answers)

    def urlopen(request: object, timeout: float) -> Answer:
        given = queue.pop(0)
        if isinstance(given, Exception):
            raise given
        return given  # type: ignore[no-any-return]

    monkeypatch.setattr(ado, "urlopen", urlopen)
    return ado.Client(
        "https://ado.example/dc", "t", clock=clock.time, sleep=clock.sleep, jitter=lambda: 0.5
    )


def test_a_retry_after_is_waited_out_and_the_request_tried_again(
    clock: Clock, monkeypatch: pytest.MonkeyPatch
) -> None:
    client = _client(clock, [refused(429, "7"), Answer(b'{"ok": 1}')], monkeypatch)
    assert client._call("https://ado.example/dc/_apis/x") == {"ok": 1}
    assert clock.slept == [7.0]
    assert client.waits == [("the server answered 429", 7.0)]


def test_a_503_without_one_backs_off(clock: Clock, monkeypatch: pytest.MonkeyPatch) -> None:
    client = _client(clock, [refused(503), refused(503), Answer()], monkeypatch)
    client._call("https://ado.example/dc/_apis/x")
    assert clock.slept == [2.5, 4.5]


def test_a_200_with_a_retry_after_slows_the_next_request(
    clock: Clock, monkeypatch: pytest.MonkeyPatch
) -> None:
    client = _client(clock, [Answer(headers={"Retry-After": "3"}), Answer()], monkeypatch)
    client._call("https://ado.example/dc/_apis/x")
    assert clock.slept == []
    client._call("https://ado.example/dc/_apis/y")
    assert clock.slept == [3.0]


def test_the_ceiling_names_the_waits(clock: Clock, monkeypatch: pytest.MonkeyPatch) -> None:
    client = _client(clock, [refused(429)] * ado.ATTEMPTS, monkeypatch)
    with pytest.raises(ado.ServerError, match="gave up after 6 tries"):
        client._call("https://ado.example/dc/_apis/x")
    assert len(clock.slept) == ado.ATTEMPTS - 1


def test_a_refused_credential_and_another_4xx_fail_at_once(
    clock: Clock, monkeypatch: pytest.MonkeyPatch
) -> None:
    client = _client(clock, [refused(401), refused(404)], monkeypatch)
    with pytest.raises(ado.CredentialRefused):
        client._call("https://ado.example/dc/_apis/x")
    with pytest.raises(ado.ServerError, match="404"):
        client._call("https://ado.example/dc/_apis/x")
    assert clock.slept == []


def test_the_waits_are_told_once_per_run(clock: Clock, monkeypatch: pytest.MonkeyPatch) -> None:
    client = _client(clock, [refused(429, "90"), Answer()], monkeypatch)
    client._call("https://ado.example/dc/_apis/x")
    assert waits.waits_text(waits.WAITED) == "The server slowed the kit: 1 waits, 1.5 min in all"
    assert waits.waits_text([]) == ""


def test_retry_after_reads_seconds_and_dates() -> None:
    assert ado.retry_after("12", 0.0) == 12.0
    assert ado.retry_after("Wed, 21 Oct 2015 07:28:00 GMT", 0.0) == 0.0
    assert ado.retry_after(None, 0.0) is None and ado.retry_after("soon", 0.0) is None
