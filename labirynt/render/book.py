"""
Złożenie całej książeczki w jeden dokument HTML.

Kolejność w pliku jest kolejnością kartek w PDF-ie: najpierw materiały
wstępne (nienumerowane), potem strony gry ściśle według numerów — tylko
wtedy odsyłacz "idź na stronę 47" trafia tam, gdzie powinien.
"""

from __future__ import annotations

from pathlib import Path

from ..book.book import Book, ViewPage
from .front_matter import render_death_page, render_front_matter, render_victory_page
from .page import render_view_page

CSS = (Path(__file__).resolve().parent / "styles" / "print.css").read_text(encoding="utf-8")


def render_book_html(book: Book) -> str:
    pages = "\n".join(
        render_view_page(page, book.death_page)
        if isinstance(page, ViewPage)
        else render_victory_page(book)
        if page.kind == "victory"
        else render_death_page(book)
        for page in book.pages
    )

    return "\n".join(
        [
            "<!doctype html>",
            '<html lang="pl">',
            "<head>",
            '<meta charset="utf-8">',
            f"<title>Labirynt — egzemplarz {book.config.seed}</title>",
            f"<style>{CSS}</style>",
            "</head>",
            "<body>",
            render_front_matter(book),
            pages,
            "</body>",
            "</html>",
        ]
    )


#: Ile kartek liczy gotowy dokument — materiały wstępne plus strony gry.
FRONT_MATTER_PAGES = 5


def total_sheets(book: Book) -> int:
    return FRONT_MATTER_PAGES + len(book.pages)
