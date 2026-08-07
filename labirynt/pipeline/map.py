"""
labirynt-map — referencyjna mapa labiryntu dla nas, nie dla gracza.
Służy do ręcznego sprawdzania, czy treść leży tam, gdzie powinna,
i czy strzałki na stronach prowadzą tam, gdzie mówi mapa.
"""

from __future__ import annotations

import argparse

from ..book.book import ViewPage, build_book
from ..book.validate import validate_book
from ..content.bestiary import BESTIARY
from ..content.flavor import EMPTY_ROOM_FLAVOR
from ..maze.ascii_art import render_ascii
from ..maze.grid import DIR_NAMES, cell_key
from ..util import OrderedSet
from .load_config import load_config

SYMBOLS = {
    "start": "S",
    "exit": "X",
    "monster": "m",
    "trap": "^",
    "shrine": "+",
    "merchant": "$",
    "empty": "·",
}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Wypisuje referencyjną mapę labiryntu.")
    parser.add_argument("--seed", type=int, default=None, help="ziarno egzemplarza")
    args = parser.parse_args(argv)

    config = load_config(args.seed)
    seed = config.seed
    book = build_book(config)
    _issues, reachability = validate_book(book)

    marks: dict[str, str] = {}
    for i, content in enumerate(book.contents):
        cell = book.grid.cell_at(i)

        symbol = SYMBOLS.get(content.type, "?")
        if content.type == "item" and content.item is not None:
            kind = content.item.kind
            symbol = (
                str(content.item.lock)
                if kind == "key"
                else "p"
                if kind == "potion"
                else "¢"
                if kind == "coins"
                else "g"
            )
        if content.type == "monster" and content.monster is not None:
            if content.monster.tier == "boss":
                symbol = "B"
        marks[cell_key(cell)] = symbol

    print(f"\nziarno {seed} — mapa labiryntu")
    print("S start  X wyjście  1-9 klucz/drzwi  m potwór  B boss")
    print("^ pułapka  + ołtarz  $ handlarz  p mikstura  ¢ monety  g ekwipunek\n")
    print(render_ascii(book.grid, marks))

    print("\nzawartość pól:")
    for i, content in enumerate(book.contents):
        if content.type == "empty":
            continue
        cell = book.grid.cell_at(i)
        if content.type == "monster" and content.monster is not None:
            label = (
                f"{content.monster.name} ({content.monster.hearts}♡, {content.monster.tier})"
            )
        elif content.type == "item" and content.item is not None:
            label = f"przedmiot: {content.item.kind}"
        else:
            label = content.type
        print(f"  {cell_key(cell)} strefa {book.plan.zone_of[i]}  {label}")

    print("\nnajkrótsze przejście (numery stron):")
    print("  " + " → ".join(str(p) for p in reachability.win_path))

    start_page = book.by_number[book.start_page]
    assert isinstance(start_page, ViewPage)
    print(
        f"\nstrona startowa {book.start_page}: pole {cell_key(start_page.cell)}, "
        f"patrzysz na {DIR_NAMES[start_page.facing]}"
    )
    for exit_ in start_page.exits:
        lock = f" (drzwi {exit_.lock})" if exit_.lock else ""
        print(f"  {exit_.move.ljust(8)} → s.{exit_.page}{lock}")

    # ------------------------------------------------------------------ #
    # Pokrycie treści — co z puli trafiło do tego egzemplarza             #
    # ------------------------------------------------------------------ #

    monster_count: dict[str, int] = {}
    props_used: OrderedSet[str] = OrderedSet()

    for content in book.contents:
        if content.type == "monster" and content.monster is not None:
            monster_count[content.monster.id] = monster_count.get(content.monster.id, 0) + 1
        if content.type == "empty" and content.sprite:
            props_used.add(content.sprite)

    print("\nbestiariusz w tym egzemplarzu:")
    for monster in BESTIARY:
        times = monster_count.get(monster.id, 0)
        print(f"  {f'{times}×' if times > 0 else ' — '} {monster.name}")

    all_props = [f.sprite for f in EMPTY_ROOM_FLAVOR if f.sprite]
    unused = [p for p in all_props if p not in props_used]

    print(f"\nrekwizyty pustych pokoi: {len(props_used)} z {len(all_props)}")
    print(f"  w tym egzemplarzu: {', '.join(props_used)}")
    if unused:
        print(f"  poza tym wydaniem: {', '.join(unused)}")
        print("  (pustych pól jest mniej niż rekwizytów — inne ziarno pokaże inne)")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
