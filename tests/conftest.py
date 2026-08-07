"""Wspólna konfiguracja testowa — ta sama liczbowo, co config/game.json."""

from __future__ import annotations

from dataclasses import replace

from labirynt.book.book import (
    GameConfig,
    MazeConfig,
    NumberingConfig,
    PlayerConfig,
    build_book,
)
from labirynt.content.place import ContentOptions

BASE = GameConfig(
    seed=20260806,
    maze=MazeConfig(width=7, height=7, braid_ratio=0.3),
    player=PlayerConfig(start_hp=14, max_hp=15, start_coins=0),
    content=ContentOptions(
        keys=3,
        monster_ratio=0.28,
        trap_ratio=0.06,
        shrines=3,
        treasures=3,
        potions=3,
        gear=2,
        merchants=2,
    ),
    numbering=NumberingConfig(min_link_distance=5),
)


def book_for(seed: int):
    return build_book(replace(BASE, seed=seed))
