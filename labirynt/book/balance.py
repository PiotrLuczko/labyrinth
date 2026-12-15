"""
Auto-strojenie trudności pod konkretne ziarno.

Każdy wydrukowany egzemplarz to jedno ziarno, a pomiary pokazały rozrzut
skuteczności od ~55% do ~89% przy tych samych ustawieniach. Gracz nie ma jak
o tym wiedzieć — dostaje albo grę bezlitosną, albo spacer.

Zamiast szukać "uniwersalnych" liczb, dobieramy startowe HP osobno dla
każdego ziarna tak, by trafić w zadaną skuteczność. To jedna liczba na
karcie postaci, więc nic nie kosztuje w druku.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .book import GameConfig, build_book, with_player
from .simulate import SimStats, simulate


@dataclass(frozen=True, slots=True)
class BalanceTarget:
    #: Docelowy odsetek wygranych rozsądnie grającego gracza.
    win_rate: float = 0.72
    #: Dopuszczalne odchylenie od celu.
    tolerance: float = 0.04
    #: Ile przejść na jeden wariant — mniej znaczy szybciej, ale głośniej.
    runs: int = 1200
    #: Przeszukiwany zakres startowego HP.
    min_hp: int = 8
    max_hp: int = 20


DEFAULT_TARGET = BalanceTarget()


@dataclass(slots=True)
class BalanceResult:
    start_hp: int
    max_hp: int
    win_rate: float
    median_turns: int
    median_hp_on_win: int
    median_score: int
    #: Wszystkie sprawdzone warianty — do wglądu, gdy wynik zaskakuje.
    probes: list[tuple[int, int, float]] = field(default_factory=list)
    within_tolerance: bool = False


def tune_start_hp(
    config: GameConfig, target: BalanceTarget = DEFAULT_TARGET
) -> BalanceResult:
    """
    Dobiera parę (start_hp, max_hp).

    Sam limit HP jest za zgrubnym pokrętłem: jeden punkt przesuwa skuteczność
    o jakieś 5pp, więc dla części ziaren żadna liczba całkowita nie trafiała
    w cel. Dlatego dopuszczamy start o punkt poniżej limitu — gracz zaczyna
    lekko poobijany, co daje pół stopnia trudności i mieści się w jednej
    linijce na karcie postaci.

    Skuteczność rośnie monotonicznie z HP, więc limit szukamy binarnie.
    """
    probes: list[tuple[int, int, float]] = []
    cache: dict[tuple[int, int], SimStats] = {}

    def measure(start_hp: int, max_hp: int) -> SimStats:
        known = cache.get((start_hp, max_hp))
        if known is not None:
            return known

        book = build_book(with_player(config, start_hp, max_hp))
        stats = simulate(book, target.runs, config.seed + 1)
        cache[(start_hp, max_hp)] = stats
        probes.append((start_hp, max_hp, stats.win_rate))
        return stats

    low = target.min_hp
    high = target.max_hp

    while low < high:
        mid = (low + high) // 2
        if measure(mid, mid).win_rate < target.win_rate:
            low = mid + 1
        else:
            high = mid

    # Wokół znalezionego limitu sprawdzamy też warianty z niepełnym startem —
    # to one wypełniają luki między kolejnymi wartościami całkowitymi.
    candidates: list[tuple[int, int]] = []
    for max_hp in (low - 1, low, low + 1):
        if max_hp < target.min_hp or max_hp > target.max_hp:
            continue
        candidates.append((max_hp, max_hp))
        if max_hp - 1 >= target.min_hp:
            candidates.append((max_hp - 1, max_hp))

    best = candidates[0]
    for candidate in candidates[1:]:
        if abs(measure(*candidate).win_rate - target.win_rate) < abs(
            measure(*best).win_rate - target.win_rate
        ):
            best = candidate

    stats = measure(*best)
    return BalanceResult(
        start_hp=best[0],
        max_hp=best[1],
        win_rate=stats.win_rate,
        median_turns=stats.median_turns,
        median_hp_on_win=stats.median_hp_on_win,
        median_score=stats.median_score,
        probes=sorted(probes, key=lambda p: (p[1], p[0])),
        within_tolerance=abs(stats.win_rate - target.win_rate) <= target.tolerance,
    )
