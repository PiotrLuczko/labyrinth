from __future__ import annotations

from dataclasses import replace

from labirynt.maze.generate import MazeOptions, distances_from, generate_maze
from labirynt.maze.grid import (
    DIRS,
    EAST,
    NORTH,
    OPEN,
    SOUTH,
    WALL,
    WEST,
    Cell,
    Grid,
    cell_key,
    door,
    is_passable,
    opposite,
    turn_left,
    turn_right,
)
from labirynt.maze.lock_and_key import plan_locks_and_keys
from labirynt.rng import create_rng

SEEDS = [1, 2, 3, 5, 8, 13, 21, 42, 777, 20260806]
OPTS = MazeOptions(width=6, height=6, braid_ratio=0.3)


# --- grid — kierunki --------------------------------------------------- #


def test_opposite_jest_inwolucja():
    for direction in DIRS:
        assert opposite(opposite(direction)) == direction


def test_cztery_obroty_w_lewo_wracaja_do_punktu_wyjscia():
    for direction in DIRS:
        assert turn_left(turn_left(turn_left(turn_left(direction)))) == direction


def test_obrot_w_lewo_i_w_prawo_znosza_sie():
    for direction in DIRS:
        assert turn_right(turn_left(direction)) == direction


def test_dwa_obroty_w_te_sama_strone_daja_kierunek_przeciwny():
    for direction in DIRS:
        assert turn_left(turn_left(direction)) == opposite(direction)


# --- grid — siatka ----------------------------------------------------- #


def test_sasiedzi_poza_siatka_sa_none():
    grid = Grid(3, 3)
    assert grid.neighbor(Cell(0, 0), NORTH) is None
    assert grid.neighbor(Cell(0, 0), WEST) is None
    assert grid.neighbor(Cell(0, 0), EAST) == Cell(1, 0)
    assert grid.neighbor(Cell(0, 0), SOUTH) == Cell(0, 1)


def test_index_i_cell_at_sa_wzajemnie_odwrotne():
    grid = Grid(6, 4)
    for i in range(grid.size):
        assert grid.index(grid.cell_at(i)) == i


def test_set_edge_ustawia_krawedz_po_obu_stronach():
    grid = Grid(3, 3)
    cell = Cell(1, 1)
    grid.set_edge(cell, EAST, OPEN)

    assert grid.edge(cell, EAST).kind == "open"
    assert grid.edge(Cell(2, 1), WEST).kind == "open"


def test_drzwi_widoczne_z_obu_stron_z_tym_samym_zamkiem():
    grid = Grid(3, 3)
    grid.set_edge(Cell(1, 1), SOUTH, door(2))

    from_other = grid.edge(Cell(1, 2), NORTH)
    assert from_other.kind == "door"
    assert from_other.lock == 2


def test_nowa_siatka_jest_zamurowana():
    grid = Grid(4, 4)
    for cell in grid.cells():
        assert grid.degree(cell) == 0


def test_is_passable_drzwi_tak_sciana_nie():
    assert is_passable(WALL) is False
    assert is_passable(OPEN) is True
    assert is_passable(door(1)) is True


# --- generate_maze ----------------------------------------------------- #


def test_kazde_pole_jest_osiagalne():
    for seed in SEEDS:
        grid = generate_maze(OPTS, create_rng(seed))
        dist = distances_from(grid, Cell(0, 0))
        assert all(d >= 0 for d in dist), f"ziarno {seed}: labirynt rozpadł się na kawałki"


def test_zadne_pole_nie_jest_odciete():
    for seed in SEEDS:
        grid = generate_maze(OPTS, create_rng(seed))
        for cell in grid.cells():
            assert grid.degree(cell) > 0, f"ziarno {seed}: pole {cell_key(cell)} bez wyjść"


def test_braiding_usuwa_slepe_zaulki():
    for seed in SEEDS:
        perfect = generate_maze(replace(OPTS, braid_ratio=0), create_rng(seed))
        braided = generate_maze(replace(OPTS, braid_ratio=0.5), create_rng(seed))

        def dead_ends(g: Grid) -> int:
            return sum(1 for c in g.cells() if g.degree(c) == 1)

        assert dead_ends(braided) < dead_ends(perfect), f"ziarno {seed}: braiding nic nie zmienił"


def test_braiding_tworzy_petle():
    for seed in SEEDS:
        grid = generate_maze(replace(OPTS, braid_ratio=0.5), create_rng(seed))
        edges = sum(
            1 for cell, direction in grid.interior_edges() if is_passable(grid.edge(cell, direction))
        )
        assert edges > grid.size - 1, f"ziarno {seed}: brak pętli, labirynt jest drzewem"


def test_ten_sam_seed_daje_ten_sam_labirynt():
    a = generate_maze(OPTS, create_rng(99))
    b = generate_maze(OPTS, create_rng(99))
    for cell in a.cells():
        for direction in DIRS:
            assert a.edge(cell, direction) == b.edge(cell, direction)


# --- plan_locks_and_keys ----------------------------------------------- #


def _plan(seed: int):
    grid = generate_maze(replace(OPTS, braid_ratio=0.2), create_rng(seed))
    return grid, plan_locks_and_keys(grid, 3, create_rng(seed))


def test_klucz_lezy_w_strefie_przed_swoimi_drzwiami():
    for seed in SEEDS:
        grid, plan = _plan(seed)
        for lock in plan.locks:
            key_zone = plan.zone_of[grid.index(lock.key)]
            assert key_zone < lock.id, (
                f"ziarno {seed}: klucz {lock.id} leży w strefie {key_zone}, "
                "czyli za drzwiami, które sam otwiera"
            )


def test_drzwi_stoja_na_moscie():
    for seed in SEEDS:
        grid, plan = _plan(seed)
        for lock in plan.locks:
            cell, direction = lock.door.cell, lock.door.dir
            before = grid.edge(cell, direction)
            grid.set_edge(cell, direction, WALL)
            dist = distances_from(grid, plan.start)
            grid.set_edge(cell, direction, before)

            neighbor = grid.neighbor(cell, direction)
            assert dist[grid.index(neighbor)] == -1, (
                f"ziarno {seed}: drzwi {lock.id} da się obejść, więc niczego nie blokują"
            )


def test_start_wyjscie_i_klucze_na_roznych_polach():
    for seed in SEEDS:
        _grid, plan = _plan(seed)
        occupied = [cell_key(c) for c in [plan.start, plan.exit, *(l.key for l in plan.locks)]]
        assert len(set(occupied)) == len(occupied), f"ziarno {seed}: kolizja pól"


def test_wyjscie_lezy_w_najglebszej_strefie():
    for seed in SEEDS:
        grid, plan = _plan(seed)
        if not plan.locks:
            continue
        deepest = max(plan.zone_of)
        assert plan.zone_of[grid.index(plan.exit)] == deepest, (
            f"ziarno {seed}: wyjście nie jest za ostatnimi drzwiami"
        )


def test_strefy_rosna_monotonicznie():
    for seed in SEEDS:
        _grid, plan = _plan(seed)
        expected = {0, *(lock.id for lock in plan.locks)}
        for zone in set(plan.zone_of):
            assert zone in expected, f"ziarno {seed}: nieznana strefa {zone}"
