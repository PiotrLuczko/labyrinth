"""
Widoki: przejście od labiryntu (pola + ściany) do grafu stron książeczki.

Strona = para (pole, kierunek patrzenia). Ruch w bok to obrót *i* krok
w jednym przejściu strony — tak działają strzałki na oryginale i dzięki temu
gracz kartkuje o połowę rzadziej, niż gdyby obrót był osobną stroną.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

from ..maze.grid import (
    Cell,
    Dir,
    Grid,
    cell_key,
    is_passable,
    opposite,
    turn_left,
    turn_right,
)

ViewId = str

#: Kierunek ruchu względem gracza — decyduje, gdzie na rysunku ląduje strzałka.
Move = str  # 'forward' | 'left' | 'right' | 'back'


@dataclass(frozen=True, slots=True)
class View:
    id: ViewId
    cell: Cell
    facing: Dir


@dataclass(frozen=True, slots=True)
class Exit:
    move: Move
    #: Kierunek świata, w którym gracz się przemieszcza (dla 'back' — nowy kierunek patrzenia).
    dir: Dir
    target: ViewId
    #: Numer zamka, jeśli po drodze stoją drzwi.
    lock: int | None = None


@dataclass(slots=True)
class ViewGraph:
    views: dict[ViewId, View] = field(default_factory=dict)
    exits: dict[ViewId, list[Exit]] = field(default_factory=dict)
    start: ViewId = ""
    #: Kolejność, w jakiej BFS ze startu napotkał widoki — używana przy numerowaniu.
    order: list[ViewId] = field(default_factory=list)


def view_id(cell: Cell, facing: Dir) -> ViewId:
    return f"{cell_key(cell)}:{facing}"


def start_facing(grid: Grid, start: Cell) -> Dir:
    """Kierunek, w którym gracz stoi na starcie: jedyne (lub pierwsze) wyjście z pola startowego."""
    exits = grid.exits(start)
    return exits[0] if exits else 0


def build_view_graph(grid: Grid, start: Cell) -> ViewGraph:
    graph = ViewGraph(start=view_id(start, start_facing(grid, start)))

    def enqueue(cell: Cell, facing: Dir) -> ViewId:
        vid = view_id(cell, facing)
        if vid not in graph.views:
            graph.views[vid] = View(vid, cell, facing)
            graph.order.append(vid)
        return vid

    enqueue(start, start_facing(grid, start))

    # BFS po grafie widoków — `order` rośnie w trakcie, więc pętla sama się domyka.
    head = 0
    while head < len(graph.order):
        view = graph.views[graph.order[head]]
        head += 1
        graph.exits[view.id] = _exits_of(grid, view, enqueue)

    return graph


def _exits_of(
    grid: Grid, view: View, enqueue: Callable[[Cell, Dir], ViewId]
) -> list[Exit]:
    result: list[Exit] = []

    def step(move: Move, direction: Dir) -> None:
        edge = grid.edge(view.cell, direction)
        if not is_passable(edge):
            return
        nxt = grid.neighbor(view.cell, direction)
        if nxt is None:
            return
        result.append(
            Exit(
                move=move,
                dir=direction,
                target=enqueue(nxt, direction),
                lock=edge.lock if edge.kind == "door" else None,
            )
        )

    step("forward", view.facing)
    step("left", turn_left(view.facing))
    step("right", turn_right(view.facing))

    # Zawrócenie jest zawsze możliwe i nie zmienia pola.
    back_dir = opposite(view.facing)
    result.append(Exit(move="back", dir=back_dir, target=enqueue(view.cell, back_dir)))

    return result


@dataclass(frozen=True, slots=True)
class Sight:
    """
    Co gracz widzi przed sobą w danym widoku — wejście dla generatora perspektywy.
    Osobno od `exits`, bo ściana też jest informacją, którą trzeba narysować.
    """

    forward: str  # 'open' | 'wall' | 'door'
    left: str
    right: str
    #: Zamki widoczne z tego miejsca, po jednym na kierunek z drzwiami.
    locks: dict[str, int] = field(default_factory=dict)

    def side(self, name: str) -> str:
        return getattr(self, name)


def sight_of(grid: Grid, view: View) -> Sight:
    def read(direction: Dir) -> tuple[str, int | None]:
        edge = grid.edge(view.cell, direction)
        if edge.kind == "door":
            return "door", edge.lock
        if edge.kind == "open":
            return "open", None
        return "wall", None

    forward, forward_lock = read(view.facing)
    left, left_lock = read(turn_left(view.facing))
    right, right_lock = read(turn_right(view.facing))

    locks: dict[str, int] = {}
    if forward_lock is not None:
        locks["forward"] = forward_lock
    if left_lock is not None:
        locks["left"] = left_lock
    if right_lock is not None:
        locks["right"] = right_lock

    return Sight(forward=forward, left=left, right=right, locks=locks)


def views_per_cell(graph: ViewGraph) -> dict[str, int]:
    """Ile widoków przypada na dane pole — używane przez walidator."""
    counts: dict[str, int] = {}
    for view in graph.views.values():
        key = cell_key(view.cell)
        counts[key] = counts.get(key, 0) + 1
    return counts


def views_of_cell(graph: ViewGraph, cell: Cell) -> list[View]:
    """Widoki, w których dane pole jest oglądane — potrzebne przy rozmieszczaniu treści."""
    return [v for v in graph.views.values() if cell_key(v.cell) == cell_key(cell)]
