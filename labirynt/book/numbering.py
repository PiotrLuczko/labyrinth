"""
Przypisanie numerów stron.

Numery muszą być wymieszane, ale nie byle jak: gdy dwie połączone strony
dostaną bliskie numery, gracz kartkujący do strony 41 mimochodem widzi
stronę 43 i podgląda, co go czeka. Dlatego po losowym przydziale robimy
przebieg naprawczy, który rozsuwa numery połączonych stron.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Mapping, Sequence

from ..rng import Rng


@dataclass(frozen=True, slots=True)
class NumberingOptions:
    #: Minimalna dozwolona różnica numerów między połączonymi stronami.
    min_distance: int
    #: Strony o z góry ustalonym numerze (np. start = 1).
    fixed: Mapping[str, int] = field(default_factory=dict)
    max_iterations: int = 200_000


@dataclass(slots=True)
class Numbering:
    number_of: dict[str, int]
    id_of: dict[int, str]
    #: Ile połączeń wciąż łamie min_distance po naprawie (docelowo 0).
    violations: int


def assign_numbers(
    ids: Sequence[str],
    links: Sequence[tuple[str, str]],
    options: NumberingOptions,
    rng: Rng,
) -> Numbering:
    fixed = options.fixed
    number_of = _initial_assignment(ids, fixed, rng)
    links_of = _adjacency(ids, links)

    def cost(node: str) -> int:
        a = number_of[node]
        total = 0
        for other in links_of.get(node, ()):
            distance = abs(a - number_of[other])
            if distance < options.min_distance:
                total += options.min_distance - distance
        return total

    swappable = [i for i in ids if i not in fixed]

    for _ in range(options.max_iterations):
        offenders = [i for i in swappable if cost(i) > 0]
        if not offenders:
            break

        a = rng.pick(offenders)
        b = rng.pick(swappable)
        if a == b:
            continue

        before = cost(a) + cost(b)
        _swap(number_of, a, b)
        after = cost(a) + cost(b)
        # Zamiana wpływa też na sąsiadów a i b, ale koszt jest symetryczny —
        # różnica lokalna wystarcza, żeby zejść do zera na tak rzadkim grafie.
        if after > before:
            _swap(number_of, a, b)

    violations = sum(
        1 for a, b in links if abs(number_of[a] - number_of[b]) < options.min_distance
    )

    id_of = {number: node for node, number in number_of.items()}

    return Numbering(number_of=number_of, id_of=id_of, violations=violations)


def _initial_assignment(
    ids: Sequence[str], fixed: Mapping[str, int], rng: Rng
) -> dict[str, int]:
    used = set(fixed.values())
    free = [n for n in range(1, len(ids) + 1) if n not in used]
    shuffled = rng.shuffle(free)

    number_of: dict[str, int] = {}
    cursor = 0
    for node in ids:
        if node in fixed:
            number_of[node] = fixed[node]
        else:
            number_of[node] = shuffled[cursor]
            cursor += 1
    return number_of


def _adjacency(
    ids: Sequence[str], links: Sequence[tuple[str, str]]
) -> dict[str, list[str]]:
    mapping: dict[str, list[str]] = {i: [] for i in ids}
    for a, b in links:
        if a == b:
            continue
        if a in mapping:
            mapping[a].append(b)
        if b in mapping:
            mapping[b].append(a)
    return mapping


def _swap(numbers: dict[str, int], a: str, b: str) -> None:
    numbers[a], numbers[b] = numbers[b], numbers[a]
