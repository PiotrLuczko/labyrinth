"""
Deterministyczny generator liczb pseudolosowych (mulberry32).

Cała gra powstaje z jednego ziarna zapisanego w config/game.json — ten sam
seed zawsze daje ten sam labirynt, te same potwory i te same numery stron.
Bez tego nie dałoby się odtworzyć wydrukowanego egzemplarza ani porównać
dwóch buildów po zmianie w kodzie.

Arytmetyka jest celowo prowadzona na 32 bitach z maską: Python liczy na
liczbach dowolnej długości, więc bez maskowania ciąg rozjechałby się już
przy pierwszym przepełnieniu.
"""

from __future__ import annotations

import math
from typing import Sequence, TypeVar

T = TypeVar("T")

MASK32 = 0xFFFFFFFF


class Rng:
    __slots__ = ("_state",)

    def __init__(self, seed: int) -> None:
        self._state = seed & MASK32

    def next(self) -> float:
        """Liczba zmiennoprzecinkowa z [0, 1)."""
        self._state = (self._state + 0x6D2B79F5) & MASK32
        t = self._state
        t = ((t ^ (t >> 15)) * (t | 1)) & MASK32
        t ^= (t + (((t ^ (t >> 7)) * (t | 61)) & MASK32)) & MASK32
        return ((t ^ (t >> 14)) & MASK32) / 4294967296

    def int(self, max_exclusive: int) -> int:
        """Liczba całkowita z [0, max)."""
        return math.floor(self.next() * max_exclusive)

    def range(self, minimum: int, maximum: int) -> int:
        """Liczba całkowita z [min, max] włącznie."""
        return minimum + self.int(maximum - minimum + 1)

    def pick(self, items: Sequence[T]) -> T:
        """Losowy element sekwencji. Rzuca przy pustej."""
        if len(items) == 0:
            raise ValueError("rng.pick: pusta tablica")
        return items[self.int(len(items))]

    def shuffle(self, items: Sequence[T]) -> list[T]:
        """Nowa, potasowana kopia listy (Fisher-Yates)."""
        copy = list(items)
        for i in range(len(copy) - 1, 0, -1):
            j = self.int(i + 1)
            copy[i], copy[j] = copy[j], copy[i]
        return copy

    def chance(self, probability: float) -> bool:
        """Prawda z zadanym prawdopodobieństwem."""
        return self.next() < probability


def create_rng(seed: int) -> Rng:
    return Rng(seed)
