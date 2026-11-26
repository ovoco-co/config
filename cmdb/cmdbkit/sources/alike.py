"""Names of one type that are likely one thing: the same once spaced and spelled alike."""

import re
from collections.abc import Iterator
from dataclasses import dataclass

LONG = 5
TOKEN = re.compile(r"[a-z0-9]+")
WORD = re.compile(r"[a-z]{3,}")
NUMBER = re.compile(r"\d+")
COMMON = 200
PREFIX = 4
WEIGHT = 0.1


def compact(name: str) -> str:
    """Return a Name without capitals, spaces, or punctuation."""
    return "".join(c for c in name.casefold() if c.isalnum())


def jaro(one: str, other: str) -> float:
    """Return the Jaro score of two strings: their matching characters and transpositions."""
    if one == other:
        return 1.0
    if not one or not other:
        return 0.0
    reach = max(max(len(one), len(other)) // 2 - 1, 0)
    taken = [False] * len(other)
    matched: list[str] = []
    for index, char in enumerate(one):
        for spot in range(max(0, index - reach), min(len(other), index + reach + 1)):
            if not taken[spot] and other[spot] == char:
                taken[spot] = True
                matched.append(char)
                break
    if not matched:
        return 0.0
    theirs = [c for c, t in zip(other, taken, strict=True) if t]
    swaps = sum(1 for a, b in zip(matched, theirs, strict=True) if a != b) / 2
    count = len(matched)
    return (count / len(one) + count / len(other) + (count - swaps) / count) / 3


def jaro_winkler(one: str, other: str) -> float:
    """Return the Jaro-Winkler score: Jaro, raised where the strings start alike."""
    score = jaro(one, other)
    start = 0
    for a, b in zip(one[:PREFIX], other[:PREFIX], strict=False):
        if a != b:
            break
        start += 1
    return score + start * WEIGHT * (1 - score)


def typos(one: str, other: str) -> int:
    """Return the letters to add, drop, change, or swap to make one word the other."""
    rows = [list(range(len(other) + 1))]
    for i, a in enumerate(one, start=1):
        row = [i]
        for k, b in enumerate(other, start=1):
            row.append(min(rows[-1][k] + 1, row[k - 1] + 1, rows[-1][k - 1] + (a != b)))
            if i > 1 and k > 1 and a == other[k - 2] and one[i - 2] == b:
                row[k] = min(row[k], rows[-2][k - 2] + 1)
        rows.append(row)
    return rows[-1][-1]


def alike(one: str, other: str) -> float | None:
    """Return how alike two Names are where they are likely one thing, or none.

    Two Names are alike where they are the same without capitals, spaces, or punctuation, or
    where they differ in one long word by one slip, or two in a word of ten letters or more.
    A short word that differs, a word with digits, such as an identifier, or numbers that differ
    keep them apart.
    """
    if one.casefold().strip() == other.casefold().strip():
        return None
    if NUMBER.findall(one) != NUMBER.findall(other):
        return None
    if compact(one) == compact(other):
        return 1.0
    words, others = TOKEN.findall(one.casefold()), TOKEN.findall(other.casefold())
    if len(words) != len(others):
        return None
    differ = [(a, b) for a, b in zip(words, others, strict=True) if a != b]
    if len(differ) != 1:
        return None
    a, b = differ[0]
    if min(len(a), len(b)) < LONG or not (a + b).isalpha():
        return None
    if typos(a, b) > (2 if min(len(a), len(b)) >= 10 else 1):
        return None
    return jaro_winkler(compact(one), compact(other))


@dataclass(frozen=True)
class Pair:
    """Two Names of one type that are likely one thing, where each is, and how alike."""

    type: str
    first: str
    first_place: str
    second: str
    second_place: str
    score: float


def candidates(names: list[str]) -> Iterator[tuple[int, int]]:
    """Return the pairs worth scoring: the same once compacted, or sharing an uncommon word."""
    blocks: dict[str, list[int]] = {}
    for index, name in enumerate(names):
        blocks.setdefault("=" + compact(name), []).append(index)
        for word in set(WORD.findall(name.casefold())):
            blocks.setdefault(word, []).append(index)
    seen: set[tuple[int, int]] = set()
    for members in blocks.values():
        if len(members) > COMMON:
            continue
        for a, first in enumerate(members):
            for second in members[a + 1 :]:
                if (first, second) not in seen:
                    seen.add((first, second))
                    yield first, second


def pairs_of(type_name: str, named: list[tuple[str, str]]) -> list[Pair]:
    """Return the likely pairs among a type's Names, each given with where it is."""
    kept: dict[str, tuple[str, str]] = {}
    for name, place in named:
        kept.setdefault(name.casefold().strip(), (name, place))
    names = list(kept.values())
    found = []
    for a, b in candidates([n for n, _ in names]):
        score = alike(names[a][0], names[b][0])
        if score is not None:
            found.append(Pair(type_name, *names[a], *names[b], round(score, 2)))
    return sorted(found, key=lambda p: (-p.score, p.first.casefold(), p.second.casefold()))
