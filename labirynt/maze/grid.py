"""
Siatka labiryntu: pola, kierunki i stany krawędzi między polami.

Układ współrzędnych: x rośnie na wschód, y rośnie na południe (jak w obrazku),
więc kierunek NORTH zmniejsza y.
"""

from __future__ import annotations

from dataclasses import dataclass

NORTH = 0
EAST = 1
SOUTH = 2
WEST = 3

Dir = int

DIRS: tuple[Dir, ...] = (NORTH, EAST, SOUTH, WEST)

DIR_NAMES: dict[Dir, str] = {
    NORTH: "północ",
    EAST: "wschód",
    SOUTH: "południe",
    WEST: "zachód",
}

DELTA: dict[Dir, tuple[int, int]] = {
    NORTH: (0, -1),
    EAST: (1, 0),
    SOUTH: (0, 1),
    WEST: (-1, 0),
}


def opposite(direction: Dir) -> Dir:
    return (direction + 2) % 4


def turn_left(direction: Dir) -> Dir:
    return (direction + 3) % 4


def turn_right(direction: Dir) -> Dir:
    return (direction + 1) % 4


@dataclass(frozen=True, slots=True)
class Edge:
    """Stan krawędzi między dwoma polami (albo między polem a granicą siatki)."""

    kind: str  # 'wall' | 'open' | 'door'
    lock: int | None = None


WALL = Edge("wall")
OPEN = Edge("open")


def door(lock: int) -> Edge:
    return Edge("door", lock)


def is_passable(edge: Edge) -> bool:
    """Czy przez tę krawędź da się w ogóle przejść (choćby po odblokowaniu drzwi)?"""
    return edge.kind != "wall"


@dataclass(frozen=True, slots=True)
class Cell:
    x: int
    y: int


class Grid:
    __slots__ = ("width", "height", "_edges")

    def __init__(self, width: int, height: int) -> None:
        self.width = width
        self.height = height
        # edges[cell_index * 4 + dir] — obie strony krawędzi trzymane zsynchronizowane.
        self._edges: list[Edge] = [WALL] * (width * height * 4)

    @property
    def size(self) -> int:
        return self.width * self.height

    def index(self, cell: Cell) -> int:
        return cell.y * self.width + cell.x

    def cell_at(self, index: int) -> Cell:
        return Cell(index % self.width, index // self.width)

    def cells(self) -> list[Cell]:
        """Wszystkie pola w kolejności indeksów."""
        return [self.cell_at(i) for i in range(self.size)]

    def contains(self, cell: Cell) -> bool:
        return 0 <= cell.x < self.width and 0 <= cell.y < self.height

    def neighbor(self, cell: Cell, direction: Dir) -> Cell | None:
        """Sąsiad w danym kierunku albo None, jeśli wychodzi poza siatkę."""
        dx, dy = DELTA[direction]
        nxt = Cell(cell.x + dx, cell.y + dy)
        return nxt if self.contains(nxt) else None

    def edge(self, cell: Cell, direction: Dir) -> Edge:
        return self._edges[self.index(cell) * 4 + direction]

    def set_edge(self, cell: Cell, direction: Dir, edge: Edge) -> None:
        """Ustawia krawędź po obu stronach naraz — inaczej ściana byłaby jednokierunkowa."""
        self._edges[self.index(cell) * 4 + direction] = edge
        other = self.neighbor(cell, direction)
        if other is not None:
            self._edges[self.index(other) * 4 + opposite(direction)] = edge

    def exits(self, cell: Cell) -> list[Dir]:
        """Kierunki, w które da się z tego pola wyjść (drzwi liczą się jako wyjście)."""
        return [d for d in DIRS if is_passable(self.edge(cell, d))]

    def degree(self, cell: Cell) -> int:
        """Liczba wyjść — 1 oznacza ślepy zaułek."""
        return len(self.exits(cell))

    def interior_edges(self) -> list[tuple[Cell, Dir]]:
        """Wszystkie krawędzie wewnętrzne, każda raz (bez duplikatu z drugiej strony)."""
        result: list[tuple[Cell, Dir]] = []
        for cell in self.cells():
            for direction in (EAST, SOUTH):
                if self.neighbor(cell, direction) is not None:
                    result.append((cell, direction))
        return result


def cell_key(cell: Cell) -> str:
    return f"{cell.x},{cell.y}"


def cell_from_key(key: str) -> Cell:
    x, y = key.split(",")
    return Cell(int(x), int(y))


def same_cell(a: Cell, b: Cell) -> bool:
    return a.x == b.x and a.y == b.y
