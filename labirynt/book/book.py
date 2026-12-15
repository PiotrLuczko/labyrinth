"""
Złożenie całej książeczki: labirynt + treść + numeracja → lista stron.

Od tego miejsca w dół nikt już nie patrzy na siatkę labiryntu — render
i walidator pracują na `Book`, czyli dokładnie na tym, co gracz ma w ręku.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Sequence

from ..content.place import ContentOptions, place_content
from ..content.types import CellContent
from ..maze.generate import MazeOptions, generate_maze
from ..maze.grid import Cell, Dir, Grid
from ..maze.lock_and_key import LockPlan, plan_locks_and_keys
from ..rng import Rng, create_rng
from .numbering import NumberingOptions, assign_numbers
from .views import Move, Sight, ViewGraph, build_view_graph, sight_of


@dataclass(frozen=True, slots=True)
class MazeConfig:
    width: int
    height: int
    braid_ratio: float


@dataclass(frozen=True, slots=True)
class PlayerConfig:
    start_hp: int
    max_hp: int
    start_coins: int


@dataclass(frozen=True, slots=True)
class NumberingConfig:
    min_link_distance: int


@dataclass(frozen=True, slots=True)
class GameConfig:
    seed: int
    maze: MazeConfig
    player: PlayerConfig
    content: ContentOptions
    numbering: NumberingConfig


@dataclass(frozen=True, slots=True)
class PageExit:
    move: Move
    dir: Dir
    #: Numer strony, na którą prowadzi ta akcja.
    page: int
    #: Numer zamka, jeśli w drodze stoją drzwi.
    lock: int | None = None


@dataclass(frozen=True, slots=True)
class ViewPage:
    id: str
    page: int
    cell: Cell
    facing: Dir
    sight: Sight
    content: CellContent
    exits: tuple[PageExit, ...]
    #: Symbol k6 w rogu — zapasowy losownik dla graczy bez kostki.
    die: int
    kind: str = "view"


@dataclass(frozen=True, slots=True)
class EndPage:
    kind: str  # 'victory' | 'death'
    id: str
    page: int
    die: int


Page = ViewPage | EndPage


@dataclass(slots=True)
class Book:
    config: GameConfig
    grid: Grid
    plan: LockPlan
    graph: ViewGraph
    contents: list[CellContent]
    pages: list[Page]
    #: Szybki dostęp po numerze strony.
    by_number: dict[int, Page]
    start_page: int
    victory_page: int
    death_page: int
    numbering_violations: int = 0


VICTORY_ID = "@victory"
DEATH_ID = "@death"


def build_book(config: GameConfig) -> Book:
    rng = create_rng(config.seed)

    grid, plan = _build_layout(config, rng)
    contents = place_content(grid, plan, config.content, rng).contents
    graph = build_view_graph(grid, plan.start)

    ids = [*graph.order, VICTORY_ID, DEATH_ID]
    links = _collect_links(graph, grid, contents)

    numbering = assign_numbers(
        ids,
        links,
        NumberingOptions(
            min_distance=config.numbering.min_link_distance,
            fixed={graph.start: 1},
        ),
        rng,
    )

    dice = _assign_dice(ids, rng)
    pages = _build_pages(graph, grid, contents, numbering.number_of, dice)

    by_number = {p.page: p for p in pages}

    return Book(
        config=config,
        grid=grid,
        plan=plan,
        graph=graph,
        contents=contents,
        pages=sorted(pages, key=lambda p: p.page),
        by_number=by_number,
        start_page=numbering.number_of[graph.start],
        victory_page=numbering.number_of[VICTORY_ID],
        death_page=numbering.number_of[DEATH_ID],
        numbering_violations=numbering.violations,
    )


LAYOUT_ATTEMPTS = 8


def _build_layout(config: GameConfig, rng: Rng) -> tuple[Grid, LockPlan]:
    """
    Labirynt i zamki naraz, bo te dwie rzeczy walczą ze sobą: braiding robi
    pętle (dobre dla rozgrywki), ale każda pętla likwiduje most, a zamki da się
    postawić wyłącznie na moście. Przy zbyt agresywnym braidingu zostaje jeden
    zamek zamiast trzech i gra robi się płytka.

    Dlatego próbujemy kilka razy, za każdym razem z łagodniejszym braidingiem,
    i bierzemy pierwszy układ z komplet zamków. Przy braid_ratio bliskim zeru
    labirynt jest drzewem, w którym każda krawędź jest mostem, więc pętla
    zawsze się kończy sukcesem albo najlepszym z dostępnych układów.
    """
    best: tuple[Grid, LockPlan] | None = None

    for attempt in range(LAYOUT_ATTEMPTS):
        relaxation = max(0.0, 1 - attempt * 0.15)
        grid = generate_maze(
            MazeOptions(
                width=config.maze.width,
                height=config.maze.height,
                braid_ratio=config.maze.braid_ratio * relaxation,
            ),
            rng,
        )
        plan = plan_locks_and_keys(grid, config.content.keys, rng)

        if len(plan.locks) >= config.content.keys:
            return grid, plan
        if best is None or len(plan.locks) > len(best[1].locks):
            best = (grid, plan)

    assert best is not None
    return best


def _collect_links(
    graph: ViewGraph, grid: Grid, contents: Sequence[CellContent]
) -> list[tuple[str, str]]:
    """
    Pary stron, których numery mają być od siebie odsunięte.
    Strona śmierci celowo nie bierze udziału — odsyła do niej cała książeczka,
    więc żadne przypisanie nie spełniłoby warunku.
    """
    links: list[tuple[str, str]] = []

    for from_id, exits in graph.exits.items():
        for exit_ in exits:
            links.append((from_id, exit_.target))

    # Wyjście prowadzi do strony zwycięstwa — też nie powinno być tuż obok.
    for view in graph.views.values():
        if contents[grid.index(view.cell)].type == "exit":
            links.append((view.id, VICTORY_ID))

    return links


def _assign_dice(ids: Sequence[str], rng: Rng) -> dict[str, int]:
    """Symbole k6 w rogach stron, rozdane równomiernie i bez związku z numerem strony."""
    faces = [(i % 6) + 1 for i in range(len(ids))]
    shuffled = rng.shuffle(faces)
    return {node: shuffled[i] for i, node in enumerate(ids)}


def _build_pages(
    graph: ViewGraph,
    grid: Grid,
    contents: Sequence[CellContent],
    numbers: dict[str, int],
    dice: dict[str, int],
) -> list[Page]:
    pages: list[Page] = []

    for view_id_ in graph.order:
        view = graph.views[view_id_]
        pages.append(
            ViewPage(
                id=view_id_,
                page=numbers[view_id_],
                cell=view.cell,
                facing=view.facing,
                sight=sight_of(grid, view),
                content=contents[grid.index(view.cell)],
                exits=tuple(
                    PageExit(
                        move=exit_.move,
                        dir=exit_.dir,
                        page=numbers[exit_.target],
                        lock=exit_.lock,
                    )
                    for exit_ in graph.exits[view_id_]
                ),
                die=dice[view_id_],
            )
        )

    pages.append(
        EndPage(kind="victory", id=VICTORY_ID, page=numbers[VICTORY_ID], die=dice[VICTORY_ID])
    )
    pages.append(EndPage(kind="death", id=DEATH_ID, page=numbers[DEATH_ID], die=dice[DEATH_ID]))

    return pages


def with_player(config: GameConfig, start_hp: int, max_hp: int) -> GameConfig:
    """Kopia konfiguracji z podmienionym HP — używana przez auto-strojenie."""
    return replace(config, player=replace(config.player, start_hp=start_hp, max_hp=max_hp))
