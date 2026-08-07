"""
labirynt-validate — buduje książeczkę i sprawdza ją od podszewki.
Kod wyjścia 1, gdy trafi się jakikolwiek błąd (ostrzeżenia przepuszczamy).
"""

from __future__ import annotations

import argparse

from ..book.book import ViewPage, build_book
from ..book.validate import format_issues, validate_book
from .load_config import load_config


def _seeds(raw: str | None) -> list[int]:
    if raw:
        return [int(s) for s in raw.split(",")]
    return [load_config().seed]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Waliduje wygenerowaną książeczkę.")
    parser.add_argument("--seed", default=None, help="ziarno lub lista ziaren po przecinku")
    args = parser.parse_args(argv)

    failed = False

    for seed in _seeds(args.seed):
        book = build_book(load_config(seed))
        issues, reachability = validate_book(book)
        errors = [i for i in issues if i.severity == "error"]
        warnings = [i for i in issues if i.severity == "warning"]

        monsters = sum(
            1
            for p in book.pages
            if isinstance(p, ViewPage) and p.content.type == "monster"
        )

        print(f"\n=== ziarno {seed} ===")
        print(
            f"stron: {len(book.pages)} | zamków: {len(book.plan.locks)} | "
            f"najkrótsze przejście: {reachability.shortest_win} kroków"
        )
        print(
            f"start: s.{book.start_page} | wyjście: s.{book.victory_page} | "
            f"śmierć: s.{book.death_page} | widoków z potworem: {monsters}"
        )
        print(f"błędy: {len(errors)} | ostrzeżenia: {len(warnings)}")

        if issues:
            print(format_issues(issues))
        if errors:
            failed = True

    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
