"""
HTML → PDF A6 przez Chromium.

`prefer_css_page_size` sprawia, że rozmiar strony bierze się z @page w CSS,
a nie z parametrów Playwrighta — dzięki temu jedno miejsce (print.css)
decyduje o formacie i podgląd w przeglądarce zgadza się z wydrukiem.
"""

from __future__ import annotations

from pathlib import Path

from playwright.sync_api import sync_playwright


def html_to_pdf(html: str, output_path: str | Path) -> None:
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        try:
            page = browser.new_page()
            page.set_content(html, wait_until="load")
            page.pdf(
                path=str(output_path),
                prefer_css_page_size=True,
                print_background=True,
                margin={"top": "0", "right": "0", "bottom": "0", "left": "0"},
            )
        finally:
            browser.close()
