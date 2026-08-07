"""
Bestiariusz. Siła potwora siedzi wyłącznie w pasku k6 i liczbie serc —
nie ma osobnych reguł do zapamiętania, bo cała mechanika walki musi zmieścić
się na wydrukowanej stronie A6.

Czytanie paska: indeks 0 to oczko ⚀, indeks 5 to ⚅.
  damage — gracz traci HP
  miss   — nic się nie dzieje, rzucaj dalej
  hit    — gracz odhacza serca potwora
"""

from __future__ import annotations

from .types import MISS as miss
from .types import Monster, damage, hit

d = damage

BESTIARY: tuple[Monster, ...] = (
    Monster(
        id="szczur",
        name="SZCZUR OLBRZYM",
        flavor="Wielkości psa i wyraźnie przekonany, że to ty tu jesteś intruzem.",
        hearts=2,
        strip=(d(1), miss, hit(), hit(), hit(), hit(2)),
        loot=2,
        sprite="szczur",
        tier="weak",
    ),
    Monster(
        id="nietoperze",
        name="CHMARA NIETOPERZY",
        flavor="Piszczą w rytmie, który podejrzanie przypomina twoje imię.",
        hearts=2,
        strip=(d(1), d(1), miss, hit(), hit(), hit(2)),
        loot=1,
        sprite="nietoperze",
        tier="weak",
    ),
    Monster(
        id="sluz",
        name="ZIELONY ŚLUZ",
        flavor="Powoli trawi kamienną posadzkę. Ma czas. Ty niekoniecznie.",
        hearts=3,
        strip=(d(1), miss, miss, hit(), hit(), hit(2)),
        loot=2,
        sprite="sluz",
        tier="weak",
    ),
    Monster(
        id="goblin",
        name="GOBLIN ZBIERACZ",
        flavor="Trzyma twoją sakiewkę. Nie wiesz kiedy ją zgubiłeś, ale to twoja.",
        hearts=3,
        strip=(d(2), d(1), miss, hit(), hit(), hit(2)),
        loot=4,
        sprite="goblin",
        tier="normal",
    ),
    Monster(
        id="szkielet",
        name="SZKIELET WOJOWNIK",
        flavor="Pyta, czy widziałeś Grzegorza. Grzegorz miał wrócić przed wiekami.",
        hearts=4,
        strip=(d(2), d(1), miss, hit(), hit(2), hit(2)),
        loot=4,
        sprite="szkielet",
        tier="normal",
    ),
    Monster(
        id="pajak",
        name="PAJĄK JASKINIOWY",
        flavor="Osiem oczu, osiem różnych opinii na twój temat.",
        hearts=4,
        strip=(d(2), d(1), miss, hit(), hit(), hit(2)),
        loot=3,
        sprite="pajak",
        tier="normal",
    ),
    Monster(
        id="ghul",
        name="GHUL",
        flavor="Zjadł poprzedniego poszukiwacza przygód. Zostawił buty — są w twoim rozmiarze.",
        hearts=6,
        strip=(d(2), d(1), miss, hit(), hit(2), hit(2)),
        loot=6,
        sprite="ghul",
        tier="strong",
    ),
    Monster(
        id="pancerz",
        name="OŻYWIONY PANCERZ",
        flavor="W środku nikogo nie ma. To go w żaden sposób nie powstrzymuje.",
        hearts=7,
        strip=(d(1), miss, miss, hit(), hit(), hit()),
        loot=5,
        sprite="pancerz",
        tier="strong",
    ),
    Monster(
        id="mimik",
        name="MIMIK",
        flavor="To była taka ładna skrzynia. Miała zawiasy i wszystko.",
        hearts=4,
        strip=(d(3), d(1), miss, hit(), hit(), hit(2)),
        loot=8,
        sprite="mimik",
        tier="strong",
    ),
    Monster(
        id="straznik",
        name="STRAŻNIK GŁĘBI",
        flavor="Stoi tu od zawsze. Uważa, że wyjście jest przereklamowane.",
        hearts=8,
        strip=(d(3), d(1), miss, hit(), hit(2), hit(2)),
        loot=12,
        sprite="straznik",
        tier="boss",
    ),
)


def monsters_by_tier(tier: str) -> list[Monster]:
    return [m for m in BESTIARY if m.tier == tier]


def expected_cost(monster: Monster) -> float:
    """Oczekiwana strata HP gracza na jedną walkę — heurystyka do rozmieszczania i balansu."""
    damage_per_roll = sum(o.hp for o in monster.strip if o.kind == "damage") / 6
    hearts_per_roll = sum(o.hearts for o in monster.strip if o.kind == "hit") / 6
    rolls = monster.hearts / hearts_per_roll
    return rolls * damage_per_roll
