"""
Wczytanie config/game.json.

Plik zostaje w camelCase, bo to on jest formatem wymiany między wydaniami —
tłumaczenie na nazwy pythonowe dzieje się tutaj, w jednym miejscu.
"""

from __future__ import annotations

import json
from pathlib import Path

from ..book.book import GameConfig, MazeConfig, NumberingConfig, PlayerConfig
from ..content.place import ContentOptions

PROJECT_ROOT = Path(__file__).resolve().parents[2]
CONFIG_PATH = PROJECT_ROOT / "config" / "game.json"


def load_config(seed: int | None = None) -> GameConfig:
    raw = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    content = raw["content"]

    return GameConfig(
        seed=raw["seed"] if seed is None else seed,
        maze=MazeConfig(
            width=raw["maze"]["width"],
            height=raw["maze"]["height"],
            braid_ratio=raw["maze"]["braidRatio"],
        ),
        player=PlayerConfig(
            start_hp=raw["player"]["startHp"],
            max_hp=raw["player"]["maxHp"],
            start_coins=raw["player"]["startCoins"],
        ),
        content=ContentOptions(
            keys=content["keys"],
            monster_ratio=content["monsterRatio"],
            trap_ratio=content["trapRatio"],
            shrines=content["shrines"],
            treasures=content["treasures"],
            potions=content["potions"],
            gear=content["gear"],
            merchants=content["merchants"],
        ),
        numbering=NumberingConfig(min_link_distance=raw["numbering"]["minLinkDistance"]),
    )
