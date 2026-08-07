"""
labirynt-play — puszcza wirtualnego gracza przez książeczkę wiele razy
i pokazuje, jak gra się zachowuje. To jest test rozgrywki, nie struktury:
walidator mówi "da się przejść", a to mówi "da się przejść i jest ciekawie".
"""

from __future__ import annotations

import argparse

from ..book.book import build_book
from ..book.simulate import simulate, trace_run
from ..util import js_round
from .load_config import load_config


def _bar(fraction: float, width: int = 28) -> str:
    return ("█" * js_round(fraction * width)).ljust(width, "·")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Symuluje rozgrywkę.")
    parser.add_argument("--seed", default=None, help="ziarno lub lista ziaren po przecinku")
    parser.add_argument("--runs", type=int, default=5000, help="liczba przejść na ziarno")
    parser.add_argument(
        "--trace",
        choices=["win", "death", "stuck"],
        default=None,
        help="wypisz zapis pierwszego przebiegu o danym wyniku",
    )
    parser.add_argument("--tail", type=int, default=0, help="ile ostatnich linii zapisu pokazać")
    args = parser.parse_args(argv)

    seeds = [int(s) for s in args.seed.split(",")] if args.seed else [load_config().seed]

    if args.trace:
        book = build_book(load_config(seeds[0]))
        found = trace_run(book, args.trace, seeds[0] + 1)

        if found is None:
            print(f'Nie trafiono przebiegu o wyniku "{args.trace}".')
        else:
            result, trace = found
            lines = trace[-args.tail :] if args.tail > 0 else trace
            print("\n".join(lines))
            print(f"\nwynik: {result.outcome} | {result.stuck_reason}")
            print(f"kroków: {result.turns} | linii zapisu: {len(trace)}")
        return 0

    for seed in seeds:
        book = build_book(load_config(seed))
        stats = simulate(book, args.runs, seed + 1)
        runs = args.runs

        print(f"\n=== ziarno {seed} — {runs} przejść ===")
        print(f"wygrane  {_bar(stats.wins / runs)} {stats.win_rate * 100:.1f}%")
        print(f"śmierć   {_bar(stats.deaths / runs)} {stats.deaths / runs * 100:.1f}%")
        print(f"utknął   {_bar(stats.stuck / runs)} {stats.stuck / runs * 100:.1f}%")
        print(
            f"mediana: {stats.median_turns} przewróconych stron | "
            f"HP na mecie: {stats.median_hp_on_win}"
        )
        print(f"walk średnio: {stats.avg_fights:.1f} | ucieczek: {stats.avg_fled:.1f}")
        print(
            f"wynik: mediana {stats.median_score} "
            f"(od {stats.score_range[0]} do {stats.score_range[1]})"
        )

        if stats.stuck_reasons:
            print("powody utknięcia:")
            for reason, count in sorted(
                stats.stuck_reasons.items(), key=lambda item: -item[1]
            ):
                print(f"  {count}× {reason}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
