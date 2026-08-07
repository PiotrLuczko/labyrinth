"""
Rozmieszczenie drzwi i kluczy metodą "lock and key".

Zamek stawiamy wyłącznie na *moście* grafu — krawędzi, której usunięcie
rozspójnia labirynt. Tylko wtedy drzwi cokolwiek blokują; przy pętlach
wprowadzonych przez braiding zwykła krawędź daje się obejść i zamek byłby
dekoracją.

Strefy zagnieżdżamy: klucz N leży w obszarze dostępnym przed drzwiami N,
a drzwi N+1 szukamy już tylko za drzwiami N. Dzięki temu kolejność zbierania
kluczy jest wymuszona konstrukcyjnie, a nie sprawdzana po fakcie.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from ..rng import Rng
from ..util import OrderedSet
from .generate import distances_from
from .grid import Cell, Dir, Grid, cell_from_key, cell_key, door, same_cell


@dataclass(frozen=True, slots=True)
class Door:
    cell: Cell
    dir: Dir


@dataclass(frozen=True, slots=True)
class Lock:
    #: Numer zamka od 1 w górę — ten sam numer nosi klucz i drzwi.
    id: int
    #: Pole i kierunek, po którego stronie stoją drzwi.
    door: Door
    #: Pole, na którym leży pasujący klucz.
    key: Cell


@dataclass(slots=True)
class LockPlan:
    start: Cell
    exit: Cell
    locks: list[Lock] = field(default_factory=list)
    #: Dla każdego pola: ile kluczy trzeba mieć, żeby tam dotrzeć (0 = strefa startowa).
    zone_of: list[int] = field(default_factory=list)


MIN_FAR_SIDE = 3
MIN_NEAR_SIDE = 2


def plan_locks_and_keys(grid: Grid, requested_locks: int, rng: Rng) -> LockPlan:
    start = _pick_start(grid, rng)

    region: OrderedSet[str] = OrderedSet(cell_key(c) for c in grid.cells())
    region_entry = start
    locks: list[Lock] = []
    zone_of = [0] * grid.size
    key_cells: list[Cell] = []

    for lock_id in range(1, requested_locks + 1):
        bridge = _pick_bridge(grid, region, region_entry, rng)
        if bridge is None:
            break  # Labirynt nie ma już mostów — kończymy z mniejszą liczbą zamków.

        near_cells = [k for k in region if k not in bridge.far_cells]

        key = _pick_key_cell(grid, near_cells, region_entry, key_cells, rng)
        if key is None:
            break

        grid.set_edge(bridge.cell, bridge.dir, door(lock_id))
        locks.append(Lock(lock_id, Door(bridge.cell, bridge.dir), key))
        key_cells.append(key)

        for k in bridge.far_cells:
            zone_of[grid.index(cell_from_key(k))] = lock_id

        region = bridge.far_cells
        nxt = grid.neighbor(bridge.cell, bridge.dir)
        assert nxt is not None
        region_entry = nxt

    exit_cell = _pick_exit(grid, region, region_entry, key_cells)
    return LockPlan(start=start, exit=exit_cell, locks=locks, zone_of=zone_of)


def _pick_start(grid: Grid, rng: Rng) -> Cell:
    """Start: ślepy zaułek przy krawędzi mapy — czytelne "wejście do lochu"."""

    def on_border(c: Cell) -> bool:
        return c.x == 0 or c.y == 0 or c.x == grid.width - 1 or c.y == grid.height - 1

    dead_ends = [c for c in grid.cells() if grid.degree(c) == 1 and on_border(c)]
    if dead_ends:
        return rng.pick(dead_ends)

    border = [c for c in grid.cells() if on_border(c)]
    return rng.pick(border if border else grid.cells())


@dataclass(slots=True)
class BridgeChoice:
    cell: Cell
    dir: Dir
    far_cells: OrderedSet[str]


def _pick_bridge(
    grid: Grid, region: OrderedSet[str], entry: Cell, rng: Rng
) -> BridgeChoice | None:
    """
    Wybiera most dzielący region możliwie równo — dzięki temu kolejne strefy
    mają porównywalny rozmiar i gra nie kończy się nagle za trzecimi drzwiami.
    """
    bridges = _find_bridges(grid, region, entry)
    if not bridges:
        return None

    scored = []
    for b in bridges:
        far_size = len(b.far_cells)
        near_size = len(region) - far_size
        if far_size < MIN_FAR_SIDE or near_size < MIN_NEAR_SIDE:
            continue
        scored.append((abs(far_size - len(region) / 2), b))

    if not scored:
        return None

    scored.sort(key=lambda item: item[0])
    # Odrobina losowości wśród najlepiej wyważonych, żeby kolejne ziarna dawały różne układy.
    top = scored[: max(1, math.ceil(len(scored) / 3))]
    return rng.pick(top)[1]


@dataclass(slots=True)
class _Frame:
    cell: Cell
    neighbors: list[tuple[Cell, Dir]]
    index: int


def _find_bridges(grid: Grid, region: OrderedSet[str], root: Cell) -> list[BridgeChoice]:
    """
    Mosty w podgrafie indukowanym na `region`, licząc tylko krawędzie już otwarte
    (wcześniej postawione drzwi są dla tego przeszukiwania ścianą).
    Klasyczny DFS z disc/low, iteracyjnie.
    """
    disc: dict[str, int] = {}
    low: dict[str, int] = {}
    parent_edge: dict[str, str] = {}
    result: list[BridgeChoice] = []
    timer = 0

    def open_neighbors(cell: Cell) -> list[tuple[Cell, Dir]]:
        out: list[tuple[Cell, Dir]] = []
        for d in grid.exits(cell):
            if grid.edge(cell, d).kind != "open":
                continue
            nxt = grid.neighbor(cell, d)
            if nxt is not None and cell_key(nxt) in region:
                out.append((nxt, d))
        return out

    stack: list[_Frame] = []

    disc[cell_key(root)] = timer
    low[cell_key(root)] = timer
    timer += 1
    stack.append(_Frame(root, open_neighbors(root), 0))

    while stack:
        frame = stack[-1]
        key = cell_key(frame.cell)

        if frame.index < len(frame.neighbors):
            nxt, _direction = frame.neighbors[frame.index]
            frame.index += 1
            next_key = cell_key(nxt)
            edge_key = "|".join(sorted([key, next_key]))

            if next_key not in disc:
                parent_edge[next_key] = edge_key
                disc[next_key] = timer
                low[next_key] = timer
                timer += 1
                stack.append(_Frame(nxt, open_neighbors(nxt), 0))
            elif parent_edge.get(key) != edge_key:
                low[key] = min(low[key], disc[next_key])
            continue

        stack.pop()
        if not stack:
            continue
        parent = stack[-1]

        parent_key = cell_key(parent.cell)
        low[parent_key] = min(low[parent_key], low[key])

        if low[key] > disc[parent_key]:
            direction = next(
                d
                for d in grid.exits(parent.cell)
                if (n := grid.neighbor(parent.cell, d)) is not None and same_cell(n, frame.cell)
            )
            result.append(
                BridgeChoice(
                    cell=parent.cell,
                    dir=direction,
                    far_cells=_component_across(grid, region, frame.cell, parent.cell),
                )
            )

    return result


def _component_across(
    grid: Grid, region: OrderedSet[str], start: Cell, blocked: Cell
) -> OrderedSet[str]:
    """Zbiór pól osiągalnych z `start` wewnątrz regionu, gdy odetniemy przejście do `blocked`."""
    seen: OrderedSet[str] = OrderedSet([cell_key(start)])
    queue: list[Cell] = [start]

    head = 0
    while head < len(queue):
        cell = queue[head]
        head += 1
        for direction in grid.exits(cell):
            if grid.edge(cell, direction).kind != "open":
                continue
            nxt = grid.neighbor(cell, direction)
            assert nxt is not None
            if same_cell(cell, start) and same_cell(nxt, blocked):
                continue
            key = cell_key(nxt)
            if key not in region or key in seen:
                continue
            seen.add(key)
            queue.append(nxt)

    return seen


def _pick_key_cell(
    grid: Grid, candidates: list[str], entry: Cell, taken: list[Cell], rng: Rng
) -> Cell | None:
    """Klucz kładziemy jak najdalej od wejścia do strefy — inaczej leżałby po drodze."""
    dist = distances_from(grid, entry)
    taken_keys = {cell_key(c) for c in taken}
    entry_key = cell_key(entry)

    usable = [
        cell_from_key(k)
        for k in candidates
        if k not in taken_keys and k != entry_key and dist[grid.index(cell_from_key(k))] >= 0
    ]

    if not usable:
        return None

    usable.sort(key=lambda c: -dist[grid.index(c)])
    top = usable[: max(1, math.ceil(len(usable) / 3))]
    return rng.pick(top)


def _pick_exit(grid: Grid, region: OrderedSet[str], entry: Cell, taken: list[Cell]) -> Cell:
    """Wyjście: najdalszy punkt ostatniej strefy, byle nie na kluczu."""
    dist = distances_from(grid, entry)
    taken_keys = {cell_key(c) for c in taken}

    candidates = [
        cell_from_key(k)
        for k in region
        if k not in taken_keys and dist[grid.index(cell_from_key(k))] >= 0
    ]

    pool = candidates if candidates else [entry]
    best = pool[0]
    for c in pool[1:]:
        if dist[grid.index(c)] > dist[grid.index(best)]:
            best = c
    return best
