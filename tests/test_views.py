from __future__ import annotations

from labirynt.book.views import build_view_graph, sight_of, view_id
from labirynt.maze.generate import MazeOptions, generate_maze
from labirynt.maze.grid import DIRS, cell_key, opposite, same_cell, turn_left, turn_right
from labirynt.maze.lock_and_key import plan_locks_and_keys
from labirynt.rng import create_rng

SEEDS = [1, 3, 7, 42, 777, 20260806]
OPTS = MazeOptions(width=6, height=6, braid_ratio=0.25)


def setup(seed: int):
    rng = create_rng(seed)
    grid = generate_maze(OPTS, rng)
    plan = plan_locks_and_keys(grid, 3, rng)
    return grid, plan, build_view_graph(grid, plan.start)


def test_widok_istnieje_gdy_gracz_moze_tak_stanac():
    for seed in SEEDS:
        grid, _plan, graph = setup(seed)

        for cell in grid.cells():
            for direction in DIRS:
                # Stanąć twarzą w kierunku dir można albo wchodząc w tę stronę
                # (otwarta krawędź za plecami), albo zawracając (otwarta przed sobą).
                standable = (
                    grid.edge(cell, direction).kind != "wall"
                    or grid.edge(cell, opposite(direction)).kind != "wall"
                )

                assert (view_id(cell, direction) in graph.views) == standable, (
                    f"ziarno {seed}: pole {cell_key(cell)} kierunek {direction}"
                )


def test_z_kazdego_widoku_da_sie_zawrocic():
    for seed in SEEDS:
        _grid, _plan, graph = setup(seed)
        for view in graph.views.values():
            back = [e for e in graph.exits[view.id] if e.move == "back"]
            assert len(back) == 1, f"ziarno {seed}: widok {view.id}"
            assert back[0].target == view_id(view.cell, opposite(view.facing))


def test_zawrocenie_dwa_razy_wraca_do_tego_samego_widoku():
    for seed in SEEDS:
        _grid, _plan, graph = setup(seed)
        for view in graph.views.values():
            once = next(e for e in graph.exits[view.id] if e.move == "back").target
            twice = next(e for e in graph.exits[once] if e.move == "back").target
            assert twice == view.id, f"ziarno {seed}: widok {view.id}"


def test_ruch_w_bok_obraca_gracza():
    for seed in SEEDS:
        _grid, _plan, graph = setup(seed)
        for view in graph.views.values():
            for exit_ in graph.exits[view.id]:
                if exit_.move == "back":
                    continue

                expected_dir = (
                    view.facing
                    if exit_.move == "forward"
                    else turn_left(view.facing)
                    if exit_.move == "left"
                    else turn_right(view.facing)
                )

                assert exit_.dir == expected_dir, f"ziarno {seed}: {view.id} {exit_.move}"
                assert graph.views[exit_.target].facing == exit_.dir


def test_kazde_przejscie_prowadzi_na_pole_sasiadujace():
    for seed in SEEDS:
        grid, _plan, graph = setup(seed)
        for view in graph.views.values():
            for exit_ in graph.exits[view.id]:
                target = graph.views[exit_.target]
                expected = (
                    view.cell if exit_.move == "back" else grid.neighbor(view.cell, exit_.dir)
                )
                assert same_cell(target.cell, expected), f"ziarno {seed}: {view.id} {exit_.move}"


def test_przejscie_przez_drzwi_niesie_numer_zamka():
    for seed in SEEDS:
        grid, plan, graph = setup(seed)
        if not plan.locks:
            continue

        for view in graph.views.values():
            for exit_ in graph.exits[view.id]:
                if exit_.move == "back":
                    continue
                edge = grid.edge(view.cell, exit_.dir)
                assert exit_.lock == (edge.lock if edge.kind == "door" else None), (
                    f"ziarno {seed}: {view.id} {exit_.move}"
                )


def test_wszystkie_widoki_sa_osiagalne_ze_startu():
    for seed in SEEDS:
        _grid, _plan, graph = setup(seed)
        seen = {graph.start}
        queue = [graph.start]

        head = 0
        while head < len(queue):
            for exit_ in graph.exits[queue[head]]:
                if exit_.target not in seen:
                    seen.add(exit_.target)
                    queue.append(exit_.target)
            head += 1

        assert len(seen) == len(graph.views), f"ziarno {seed}: osierocone widoki"


def test_sight_opisuje_trzy_kierunki_ktore_gracz_widzi():
    for seed in SEEDS:
        grid, _plan, graph = setup(seed)
        for view in graph.views.values():
            sight = sight_of(grid, view)

            def expect(direction: int, _grid=grid, _view=view) -> str:
                edge = _grid.edge(_view.cell, direction)
                return "door" if edge.kind == "door" else "open" if edge.kind == "open" else "wall"

            assert sight.forward == expect(view.facing)
            assert sight.left == expect(turn_left(view.facing))
            assert sight.right == expect(turn_right(view.facing))


def test_numer_zamka_tylko_tam_gdzie_sa_drzwi():
    for seed in SEEDS:
        grid, _plan, graph = setup(seed)
        for view in graph.views.values():
            sight = sight_of(grid, view)
            for side in ("forward", "left", "right"):
                assert (side in sight.locks) == (sight.side(side) == "door"), (
                    f"ziarno {seed}: {view.id} {side}"
                )
