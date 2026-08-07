"""
labirynt-sprites — arkusz podglądowy wszystkich sylwetek, każda osadzona
w prawdziwym kadrze korytarza.

Powstał, bo ocenianie rysunków przez polowanie na właściwą stronę w PDF-ie
było wolne i mylące: sylwetka wygląda inaczej sama, a inaczej na tle muru
i w skali, w jakiej naprawdę pójdzie do druku.

  labirynt-sprites                — wszystkie
  labirynt-sprites szczur,ghul    — wybrane
"""

from __future__ import annotations

import argparse

from playwright.sync_api import sync_playwright

from ..art.corridor import corridor_svg
from ..art.sprites import sprite_svg
from ..book.views import Sight
from ..content.bestiary import BESTIARY
from ..util import polish_plural
from .load_config import PROJECT_ROOT

PROPS = [
    "klucz",
    "mikstura",
    "monety",
    "ekwipunek",
    "oltarz",
    "handlarz",
    "pulapka",
    "but",
    "zaciek",
    "kosci",
    "wiadro",
    "pochodnia",
]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Arkusz podglądowy sylwetek.")
    parser.add_argument(
        "ids", nargs="?", default=None, help="lista identyfikatorów po przecinku"
    )
    args = parser.parse_args(argv)

    selected = [i for i in args.ids.split(",") if i] if args.ids else []
    ids = selected if selected else [m.sprite for m in BESTIARY] + PROPS

    sight = Sight(forward="wall", left="wall", right="wall", locks={})

    cards = "".join(
        f'<figure><div class="kadr">{corridor_svg(sight, [], sprite_svg(i))}</div>'
        f"<figcaption>{i}</figcaption></figure>"
        for i in ids
    )

    html = f"""<!doctype html><meta charset="utf-8"><style>
  body {{ margin: 0; padding: 16px; background: #8a8a8a;
         font: 13px system-ui, sans-serif; display: flex; flex-wrap: wrap; gap: 14px; }}
  figure {{ margin: 0; background: #fff; padding: 8px; border-radius: 6px; }}
  .kadr {{ width: 300px; border: 2px solid #111; border-radius: 6px; overflow: hidden; }}
  .kadr svg {{ display: block; width: 100%; }}
  figcaption {{ text-align: center; font-weight: 700; padding-top: 6px; }}
</style>{cards}"""

    out_dir = PROJECT_ROOT / "out"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "sylwetki.png"

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page(
            viewport={"width": 1320, "height": 900}, device_scale_factor=2
        )
        page.set_content(html, wait_until="load")
        page.screenshot(path=str(out_path), full_page=True)
        browser.close()

    sylwetki = polish_plural(len(ids), "sylwetka", "sylwetki", "sylwetek")
    print(f"{len(ids)} {sylwetki} → {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
