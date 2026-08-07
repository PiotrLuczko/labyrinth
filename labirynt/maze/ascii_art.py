"""
Rysunek labiryntu w ASCII — narzędzie diagnostyczne dla nas, nie dla gracza.
Pozwala na oko sprawdzić, czy generator nie produkuje bzdur, zanim
zainwestujemy w render PDF.
"""

from __future__ import annotations

from .grid import EAST, SOUTH, Cell, Grid, cell_key


def render_ascii(grid: Grid, marks: dict[str, str] | None = None) -> str:
    marks = marks or {}
    lines: list[str] = ["+" + "---+" * grid.width]

    for y in range(grid.height):
        mid = "|"
        bottom = "+"

        for x in range(grid.width):
            cell = Cell(x, y)
            mid += f" {marks.get(cell_key(cell), ' ')} "

            east = grid.edge(cell, EAST)
            mid += " " if east.kind == "open" else str(east.lock) if east.kind == "door" else "|"

            south = grid.edge(cell, SOUTH)
            if south.kind == "open":
                bottom += "   "
            elif south.kind == "door":
                bottom += f"-{south.lock}-"
            else:
                bottom += "---"
            bottom += "+"

        lines.append(mid)
        lines.append(bottom)

    return "\n".join(lines)
