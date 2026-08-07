"""
labirynt-balance — dobiera startowe HP dla każdego ziarna tak, żeby gra była
porównywalnie trudna niezależnie od tego, jaki labirynt wypadł.
"""

from __future__ import annotations

import argparse
from dataclasses import replace

from ..book.balance import DEFAULT_TARGET, tune_start_hp
from .load_config import load_config


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Stroi trudność pod ziarno.")
    parser.add_argument("--seed", default=None, help="ziarno lub lista ziaren po przecinku")
    parser.add_argument("--runs", type=int, default=None, help="przejść na jeden wariant")
    args = parser.parse_args(argv)

    seeds = [int(s) for s in args.seed.split(",")] if args.seed else [load_config().seed]
    target = DEFAULT_TARGET if args.runs is None else replace(DEFAULT_TARGET, runs=args.runs)

    print(
        f"cel: {target.win_rate * 100:.0f}% wygranych ±{target.tolerance * 100:g}pp\n"
    )
    print("ziarno         HP  wygrane  stron  HP na mecie  wynik")

    for seed in seeds:
        result = tune_start_hp(load_config(seed), target)
        flag = "" if result.within_tolerance else "  ← poza tolerancją"
        hp = f"{result.start_hp}/{result.max_hp}"

        print(
            f"{str(seed).ljust(11)} {hp.rjust(5)}  "
            f"{f'{result.win_rate * 100:.1f}'.rjust(6)}%  "
            f"{str(result.median_turns).rjust(5)}  "
            f"{str(result.median_hp_on_win).rjust(11)}  "
            f"{str(result.median_score).rjust(5)}{flag}"
        )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
