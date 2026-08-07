"""
Generacja labiryntu: recursive backtracker + braiding.

Sam backtracker daje labirynt "doskonały" — drzewo bez pętli. Taki labirynt
rozwiązuje reguła lewej ręki i gra staje się bezmyślna, dlatego po wykopaniu
korytarzy usuwamy część ślepych zaułków (braiding), tworząc pętle.
"""

from __future__ import annotations

from dataclasses import dataclass

from ..rng import Rng
from ..util import js_round
from .grid import DIRS, OPEN, Cell, Grid, cell_key, is_passable


@dataclass(frozen=True, slots=True)
class MazeOptions:
    width: int
    height: int
    #: Ułamek ślepych zaułków do rozbicia, 0..1.
    braid_ratio: float


def generate_maze(options: MazeOptions, rng: Rng) -> Grid:
    grid = Grid(options.width, options.height)
    _carve(grid, rng)
    _braid(grid, options.braid_ratio, rng)
    return grid


def _carve(grid: Grid, rng: Rng) -> None:
    """Recursive backtracker (iteracyjny — 36 pól zmieściłoby się na stosie, ale po co ryzykować)."""
    visited: set[str] = set()
    start = Cell(rng.int(grid.width), rng.int(grid.height))
    stack: list[Cell] = [start]
    visited.add(cell_key(start))

    while stack:
        current = stack[-1]
        candidates = [
            d
            for d in rng.shuffle(DIRS)
            if (nxt := grid.neighbor(current, d)) is not None and cell_key(nxt) not in visited
        ]

        if not candidates:
            stack.pop()
            continue

        direction = candidates[0]
        nxt = grid.neighbor(current, direction)
        assert nxt is not None
        grid.set_edge(current, direction, OPEN)
        visited.add(cell_key(nxt))
        stack.append(nxt)


def _braid(grid: Grid, ratio: float, rng: Rng) -> None:
    """
    Rozbija część ślepych zaułków, przebijając ścianę do sąsiada.
    Preferujemy przebicie do sąsiada, który sam nie jest ślepym zaułkiem —
    łączenie dwóch ślepych końców tworzy odizolowany kikut zamiast pętli.
    """
    dead_ends = [c for c in grid.cells() if grid.degree(c) == 1]
    target = js_round(len(dead_ends) * ratio)

    for cell in rng.shuffle(dead_ends)[:target]:
        # Stan mógł się zmienić przez wcześniejsze przebicia w tej pętli.
        if grid.degree(cell) != 1:
            continue

        blocked = [
            d
            for d in DIRS
            if grid.neighbor(cell, d) is not None and not is_passable(grid.edge(cell, d))
        ]
        if not blocked:
            continue

        preferred = [d for d in blocked if grid.degree(grid.neighbor(cell, d)) > 1]
        direction = rng.pick(preferred if preferred else blocked)
        grid.set_edge(cell, direction, OPEN)


def distances_from(grid: Grid, start: Cell) -> list[int]:
    """Odległości (liczba kroków) od punktu startowego do każdego pola; -1 gdy nieosiągalne."""
    dist = [-1] * grid.size
    dist[grid.index(start)] = 0
    queue: list[Cell] = [start]

    head = 0
    while head < len(queue):
        cell = queue[head]
        head += 1
        d = dist[grid.index(cell)]
        for direction in grid.exits(cell):
            nxt = grid.neighbor(cell, direction)
            assert nxt is not None
            if dist[grid.index(nxt)] == -1:
                dist[grid.index(nxt)] = d + 1
                queue.append(nxt)

    return dist
