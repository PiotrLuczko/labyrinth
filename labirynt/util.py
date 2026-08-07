"""
Drobiazgi wspólne dla całego generatora.

Dwie rzeczy, których Python nie robi tak jak trzeba, a od których zależy
powtarzalność wydruku:

 1. **Zaokrąglanie połówek.** `round()` w Pythonie zaokrągla do parzystej,
    więc `round(0.5)` to 0. Rozmieszczanie treści liczy budżety przez
    zaokrąglanie ułamków pól, a bankierskie zaokrąglenie przesuwałoby je
    o jedną pozycję względem pierwowzoru.
 2. **Kolejność w zbiorach.** `set` w Pythonie nie ma kolejności, a algorytmy
    mostów i kluczy losują z posortowanych *podzbiorów* — przy nieustalonej
    kolejności ten sam seed dawałby inny labirynt przy każdym uruchomieniu.
    Stąd `OrderedSet`, czyli zbiór o kolejności wstawiania.
"""

from __future__ import annotations

import math
from typing import Generic, Iterable, Iterator, TypeVar

T = TypeVar("T")


def js_round(value: float) -> int:
    """Zaokrąglenie połówek zawsze w górę, jak `Math.round`."""
    return math.floor(value + 0.5)


def num(value: float | int) -> str:
    """
    Liczba w tekście SVG: bez zbędnego „.0" na końcu.

    Bez tego każda współrzędna całkowita wychodziłaby jako „150.0" — poprawnie,
    ale dokument puchnie, a różnice względem pierwowzoru trudno porównać.
    """
    if isinstance(value, int):
        return str(value)
    if value == int(value) and abs(value) < 1e16:
        return str(int(value))
    return repr(value)


def fixed(value: float, digits: int) -> str:
    """Odpowiednik `toFixed` — stała liczba miejsc po przecinku."""
    return f"{value:.{digits}f}"


def polish_plural(count: int, one: str, few: str, many: str) -> str:
    """
    Rzeczownik odmieniony przez liczebnik: „1 moneta", „4 monety", „6 monet".

    Liczba monet w sakiewce jest losowana z 2..6, więc na wydrukowanych stronach
    wychodziło i „4 monety", i „6 monet" — a szablon miał tam jedną, sztywną
    formę. Błędu nie da się poprawić po wydruku, a rzuca się w oczy od razu.

    Reguła polska: 1 → mianownik liczby pojedynczej, końcówki 2-4 (poza 12-14)
    → mianownik mnogiej, reszta → dopełniacz mnogiej.
    """
    if count == 1:
        return one
    if count % 10 in (2, 3, 4) and count % 100 not in (12, 13, 14):
        return few
    return many


class OrderedSet(Generic[T]):
    """Zbiór zachowujący kolejność wstawiania (opakowany `dict`)."""

    __slots__ = ("_items",)

    def __init__(self, items: Iterable[T] = ()) -> None:
        self._items: dict[T, None] = dict.fromkeys(items)

    def add(self, item: T) -> None:
        self._items[item] = None

    def discard(self, item: T) -> None:
        self._items.pop(item, None)

    def clear(self) -> None:
        self._items.clear()

    def copy(self) -> "OrderedSet[T]":
        return OrderedSet(self._items)

    def __contains__(self, item: object) -> bool:
        return item in self._items

    def __iter__(self) -> Iterator[T]:
        return iter(self._items)

    def __len__(self) -> int:
        return len(self._items)

    def __repr__(self) -> str:
        return f"OrderedSet({list(self._items)!r})"
