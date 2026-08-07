"""
labirynt-build — pełny łańcuch: labirynt → HTML → PDF A6 → imposycja 4-up A4.

Build celowo pada przy pierwszym błędzie walidacji. Zerwany odsyłacz wychodzi
na jaw dopiero po wydrukowaniu i pocięciu stu kartek, więc lepiej zatrzymać
się tutaj niż tłumaczyć graczowi, czemu strona 47 prowadzi donikąd.
"""

from __future__ import annotations

import argparse
import sys

from ..book.book import build_book
from ..book.validate import format_issues, validate_book
from ..render.book import render_book_html, total_sheets
from ..util import polish_plural
from .build_pdf import html_to_pdf
from .impose import impose_four_up
from .load_config import PROJECT_ROOT, load_config


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Buduje książeczkę do druku.")
    parser.add_argument("--seed", type=int, default=None, help="ziarno egzemplarza")
    parser.add_argument(
        "--imposycja",
        choices=["cut-stack", "reading"],
        default="cut-stack",
        help="układ czterech stron A6 na arkuszu A4",
    )
    args = parser.parse_args(argv)

    config = load_config(args.seed)
    out_dir = PROJECT_ROOT / "out"
    out_dir.mkdir(parents=True, exist_ok=True)

    print(f"Ziarno {config.seed} — buduję książeczkę…")

    book = build_book(config)
    issues, _ = validate_book(book)
    errors = [i for i in issues if i.severity == "error"]

    if issues:
        print(format_issues(issues))
    if errors:
        bledy = polish_plural(len(errors), "błąd", "błędy", "błędów")
        print(
            f"\nPrzerwane: {len(errors)} {bledy} walidacji. PDF nie powstał.",
            file=sys.stderr,
        )
        return 1

    html = render_book_html(book)
    html_path = out_dir / "book.html"
    html_path.write_text(html, encoding="utf-8")
    print(f"HTML:      {html_path}")

    a6_path = out_dir / "labirynt-a6.pdf"
    html_to_pdf(html, a6_path)
    total = total_sheets(book)
    strony = polish_plural(total, "strona", "strony", "stron")
    print(f"PDF A6:    {a6_path}  ({total} {strony})")

    a4_path = out_dir / "labirynt-a4-4up.pdf"
    sheets, _pages = impose_four_up(a6_path, a4_path, args.imposycja)
    arkusze = polish_plural(sheets, "arkusz", "arkusze", "arkuszy")
    print(f"PDF A4:    {a4_path}  ({sheets} {arkusze}, układ {args.imposycja})")

    print(
        f"\nGotowe. Start na stronie {book.start_page}, "
        f"wyjście na {book.victory_page}, śmierć na {book.death_page}."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
