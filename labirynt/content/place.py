"""
Rozmieszczenie treści po polach labiryntu.

Trudność rośnie ze strefą (ile kluczy trzeba mieć, żeby tu dotrzeć), a nie
z odległości w krokach — dzięki temu gracz, który wróci do strefy startowej
po zapasy, nie trafia nagle na ghula.

Boss stoi zawsze przy wyjściu: to jedyne miejsce, w którym gracz na pewno
będzie i którego nie da się obejść.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Callable

from ..maze.generate import distances_from
from ..maze.grid import Cell, Grid, same_cell
from ..maze.lock_and_key import LockPlan
from ..rng import Rng
from ..util import js_round
from .bestiary import BESTIARY, expected_cost, monsters_by_tier
from .flavor import (
    EMPTY_ROOM_FLAVOR,
    GEAR,
    ITEM_FLAVOR,
    MERCHANT_FLAVOR,
    PRICES,
    SHRINE_FLAVOR,
    TRAPS,
    RoomFlavor,
)
from .types import (
    CellContent,
    MerchantOffer,
    Monster,
    coins_item,
    empty_content,
    gear_item,
    item_content,
    key_item,
    merchant_content,
    monster_content,
    potion_item,
    shrine_content,
    trap_content,
)
from .types import EXIT_CONTENT, START_CONTENT


@dataclass(frozen=True, slots=True)
class ContentOptions:
    monster_ratio: float
    trap_ratio: float
    shrines: int
    treasures: int
    potions: int
    gear: int
    merchants: int
    keys: int = 0


@dataclass(slots=True)
class Placement:
    #: Zawartość każdego pola, indeksowana jak Grid.
    contents: list[CellContent]
    #: Ile kluczy trzeba, żeby dotrzeć do danego pola.
    zone_of: list[int]


def place_content(grid: Grid, plan: LockPlan, options: ContentOptions, rng: Rng) -> Placement:
    contents: list[CellContent | None] = [None] * grid.size

    def put(cell: Cell, content: CellContent) -> None:
        contents[grid.index(cell)] = content

    put(plan.start, START_CONTENT)
    put(plan.exit, EXIT_CONTENT)
    for lock in plan.locks:
        put(lock.key, item_content(key_item(lock.id), ITEM_FLAVOR["key"]))

    _place_boss(grid, plan, contents, put)

    # Pola, na których wolno jeszcze cokolwiek położyć, w losowej kolejności.
    free = rng.shuffle([c for c in grid.cells() if contents[grid.index(c)] is None])
    cursor = 0

    def take() -> Cell | None:
        nonlocal cursor
        if cursor >= len(free):
            return None
        cell = free[cursor]
        cursor += 1
        return cell

    def take_best(score: Callable[[Cell], float]) -> Cell | None:
        """Bierze najlepsze wolne pole wg oceny; przy remisie pierwsze z brzegu."""
        nonlocal cursor
        best_index = -1
        best_score = -math.inf
        for i in range(cursor, len(free)):
            value = score(free[i])
            if value > best_score:
                best_score = value
                best_index = i
        if best_index < 0:
            return None
        free[cursor], free[best_index] = free[best_index], free[cursor]
        cell = free[cursor]
        cursor += 1
        return cell

    start_dist = distances_from(grid, plan.start)

    def has_monster(cell: Cell) -> bool:
        content = contents[grid.index(cell)]
        return content is not None and content.type == "monster"

    def monster_score(cell: Cell) -> float:
        """
        Ocena pola pod potwora. Karzemy dwie rzeczy, które psuły rozgrywkę:
        sąsiedztwo innego potwora (korytarz zamieniał się w ciąg walk bez szansy
        na leczenie) i bliskość startu (gracz ginął, zanim rozczytał zasady).
        """
        neighbours = [grid.neighbor(cell, d) for d in grid.exits(cell)]
        crowding = sum(1 for n in neighbours if n is not None and has_monster(n))
        distance = start_dist[grid.index(cell)]
        return -crowding * 10 + min(distance, 4) * 3

    max_zone = max(plan.zone_of)

    def supply_score(target_zone: int) -> Callable[[Cell], float]:
        """
        Ocena pod zapasy (ołtarze, mikstury). Każdy zapas dostaje własną strefę
        docelową, rozłożoną równomiernie po całej trasie.

        Losowe rozmieszczenie wrzucało oba ołtarze w jeden róg: raz do strefy
        startowej (walka z bossem bez leczenia), raz do końcowych (początek bez
        marginesu błędu). Jedno i drugie psuło rozgrywkę, więc pozycję zapasów
        wyznaczamy, zamiast losować.
        """

        def score(cell: Cell) -> float:
            zone = plan.zone_of[grid.index(cell)]
            return -abs(zone - target_zone) * 10 + min(start_dist[grid.index(cell)], 8)

        return score

    def spread_zones(count: int, shifted: bool) -> list[int]:
        """Ołtarze na końcach trasy, mikstury pomiędzy nimi — żeby się nie dublowały."""
        if count <= 1:
            return [js_round(max_zone / 2)] * count
        if shifted:
            return [js_round((i + 0.5) * max_zone / count) for i in range(count)]
        return [js_round(i * max_zone / (count - 1)) for i in range(count)]

    budget = {
        "monsters": max(0, js_round(grid.size * options.monster_ratio) - 1),  # -1 na bossa
        "traps": js_round(grid.size * options.trap_ratio),
        "shrines": options.shrines,
        "treasures": options.treasures,
        "potions": options.potions,
        "gear": min(options.gear, len(GEAR)),
        "merchants": options.merchants,
    }

    # Najpierw wybieramy *pola*, dopiero potem przypisujemy im gatunki.
    # Losowanie gatunku osobno dla każdego pola dawało powtórzenia jednych
    # potworów i zera przy innych — w jednym egzemplarzu szkielet wychodził
    # trzy razy, a goblin, ghul, pancerz i mimik nie pojawiały się wcale.
    monster_cells: list[Cell] = []
    for _ in range(budget["monsters"]):
        cell = take_best(monster_score)
        if cell is None:
            break
        monster_cells.append(cell)
        # Znacznik, żeby kolejne pola widziały już zajęte sąsiedztwo.
        put(cell, monster_content(BESTIARY[0]))

    # Słabsze bliżej startu: pola po strefie i odległości, gatunki po koszcie walki.
    ordered_cells = sorted(
        monster_cells,
        key=lambda c: (plan.zone_of[grid.index(c)], start_dist[grid.index(c)]),
    )
    roster = _species_roster(len(ordered_cells), rng)
    for i, cell in enumerate(ordered_cells):
        put(cell, monster_content(roster[i]))

    for _ in range(budget["traps"]):
        cell = take()
        if cell is None:
            break
        trap = rng.pick(TRAPS)
        put(cell, trap_content(trap.name, trap.flavor, trap.damage))

    for target_zone in spread_zones(budget["shrines"], False):
        cell = take_best(supply_score(target_zone))
        if cell is None:
            break
        put(cell, shrine_content(rng.pick(SHRINE_FLAVOR)))

    # Ekwipunek trafia do labiryntu *przed* handlarzami, bo handlarze sprzedają
    # dokładnie to, co się w labiryncie nie zmieściło. Dzięki temu żadna rzecz
    # nie występuje dwa razy, a gracz ma jak zdobyć każdą z nich.
    gear_in_maze = rng.shuffle(GEAR)[: budget["gear"]]
    for gear in gear_in_maze:
        cell = take()
        if cell is None:
            break
        put(cell, item_content(gear_item(gear.id, gear.name, gear.effect), gear.flavor))

    placed_ids = {g.id for g in gear_in_maze}
    for_sale = [g for g in GEAR if g.id not in placed_ids]
    gear_cursor = 0

    for target_zone in spread_zones(budget["merchants"], True):
        cell = take_best(supply_score(target_zone))
        if cell is None:
            break

        offers = [MerchantOffer("potion", price=PRICES["potion"], heal=3)]
        gear = for_sale[gear_cursor] if gear_cursor < len(for_sale) else None
        gear_cursor += 1
        if gear is not None:
            offers.append(
                MerchantOffer(
                    "gear",
                    price=PRICES["gear"],
                    id=gear.id,
                    name=gear.name,
                    effect=gear.effect,
                )
            )
        else:
            offers.append(MerchantOffer("heal", price=PRICES["heal"]))

        put(cell, merchant_content(rng.pick(MERCHANT_FLAVOR), offers))

    for target_zone in spread_zones(budget["potions"], True):
        cell = take_best(supply_score(target_zone))
        if cell is None:
            break
        put(cell, item_content(potion_item(3), ITEM_FLAVOR["potion"]))

    for _ in range(budget["treasures"]):
        cell = take()
        if cell is None:
            break
        put(cell, item_content(coins_item(rng.range(2, 6)), ITEM_FLAVOR["coins"]))

    # Reszta to puste pokoje. Pustych pól jest mniej niż tekstów, więc kolejność
    # decyduje o tym, co w ogóle trafi do druku — dlatego najpierw idą opisy
    # z rekwizytem, a teksty czysto nastrojowe co czwarty, dla oddechu.
    flavors = _mix_flavors(rng)
    flavor_index = 0
    for i in range(len(contents)):
        if contents[i] is None:
            flavor = flavors[flavor_index % len(flavors)]
            flavor_index += 1
            contents[i] = empty_content(flavor.text, flavor.sprite, flavor.placement)

    return Placement(contents=[c for c in contents if c is not None], zone_of=plan.zone_of)


def _place_boss(
    grid: Grid,
    plan: LockPlan,
    contents: list[CellContent | None],
    put: Callable[[Cell, CellContent], None],
) -> None:
    """Boss ląduje na polu sąsiadującym z wyjściem; gdy takiego nie ma — na samym wyjściu obok."""
    bosses = monsters_by_tier("boss")
    boss = bosses[0] if bosses else BESTIARY[-1]
    dist = distances_from(grid, plan.exit)

    candidates = [
        c
        for c in grid.cells()
        if contents[grid.index(c)] is None
        and not same_cell(c, plan.start)
        and dist[grid.index(c)] >= 0
    ]
    candidates.sort(key=lambda c: dist[grid.index(c)])

    if candidates:
        put(candidates[0], monster_content(boss))


def _species_roster(count: int, rng: Rng) -> list[Monster]:
    """
    Obsada potworów dla zadanej liczby pól, ułożona od najlżejszej walki.

    Gdy pól jest tyle co gatunków albo więcej, każdy gatunek wystąpi choć raz —
    inaczej połowa bestiariusza nigdy nie trafiała do wydrukowanego egzemplarza.
    Gdy pól jest mniej, wybieramy równomiernie po całej krzywej trudności,
    żeby nie zostały same szczury.
    """
    if count <= 0:
        return []

    pool = sorted((m for m in BESTIARY if m.tier != "boss"), key=expected_cost)

    if count <= len(pool):
        return [pool[js_round(i * (len(pool) - 1) / max(1, count - 1))] for i in range(count)]

    roster = list(pool)
    while len(roster) < count:
        roster.append(rng.pick(pool))
    return sorted(roster, key=expected_cost)


def _mix_flavors(rng: Rng) -> list[RoomFlavor]:
    """
    Opisy pustych pokoi: najpierw wszystkie z rekwizytem, dopiero potem
    nastrojowe.

    Pustych pól wychodzi około ośmiu, a opisów z rysunkiem jest dwa razy tyle —
    kolejność decyduje więc o tym, co w ogóle trafi do druku. Pokój z narysowanym
    rekwizytem niesie więcej niż sam tekst, więc dostaje pierwszeństwo; teksty
    czysto nastrojowe wchodzą tylko wtedy, gdy rekwizytów zabraknie.

    Reszta puli nie idzie na marne — przy innym ziarnie wypadają inne rekwizyty,
    więc dwa egzemplarze gry pokazują różne drobiazgi. `labirynt-map` wypisuje,
    które trafiły do danego egzemplarza.
    """
    return [
        *rng.shuffle([f for f in EMPTY_ROOM_FLAVOR if f.sprite]),
        *rng.shuffle([f for f in EMPTY_ROOM_FLAVOR if not f.sprite]),
    ]
