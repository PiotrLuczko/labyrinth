"""
Symulator rozgrywki — wirtualny gracz przechodzi wydrukowaną książeczkę.

Kluczowe założenie: symulowany gracz widzi *dokładnie tyle, co człowiek
z notesem w ręku*. Nie zna kształtu labiryntu, tylko to, co sam zmapował,
i planuje trasę po własnej, niekompletnej mapie. Symulacja, która ściąga
z pełnego grafu, powiedziałaby nam wyłącznie, że generator działa —
a chcemy wiedzieć, czy gra jest do przejścia i czy jest uczciwa.

Zasada blokady: dopóki potwór na polu żyje, jedynym wyjściem ze strony jest
"zawróć". Bez tego gracz obchodziłby każdą walkę bokiem i cała mechanika
byłaby dekoracją.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Callable, Sequence

from ..content.bestiary import expected_cost
from ..content.types import CellContent, Monster, final_score
from ..maze.grid import cell_key
from ..rng import Rng, create_rng
from ..util import OrderedSet
from .book import Book, PageExit, ViewPage


@dataclass(slots=True)
class SimResult:
    outcome: str  # 'win' | 'death' | 'stuck'
    #: Ile razy gracz przewrócił stronę.
    turns: int
    hp: int
    coins: int
    fights: int
    fled: int
    potions_drunk: int
    keys_found: int
    #: Wynik wpisywany na stronie zwycięstwa; 0 przy przegranej.
    score: int
    #: Powód, dla którego gracz utknął — pusty przy wygranej i śmierci.
    stuck_reason: str


@dataclass(slots=True)
class SimStats:
    runs: int
    wins: int
    deaths: int
    stuck: int
    win_rate: float
    median_turns: int
    median_hp_on_win: int
    #: Mediana i rozstęp wyniku wśród wygranych — miara opłacalności zbaczania po skarby.
    median_score: int
    score_range: tuple[int, int]
    avg_fights: float
    avg_fled: float
    #: Rozkład: ile razy gra skończyła się na danym HP.
    hp_histogram: dict[int, int]
    stuck_reasons: dict[str, int]


MAX_TURNS = 4000

#: Koszt ucieczki z walki w HP — stały, żeby zasada zmieściła się na stronie.
FLEE_COST = 2


# ------------------------------------------------------------------ #
# Stan gracza                                                         #
# ------------------------------------------------------------------ #


@dataclass(slots=True)
class KnownCell:
    #: Numery stron, z których oglądaliśmy to pole.
    pages: set[int]
    #: Czy wiemy już, co na tym polu jest.
    content: CellContent


@dataclass(slots=True)
class PlayerState:
    page: int
    hp: int
    max_hp: int
    coins: int
    keys: OrderedSet[int] = field(default_factory=OrderedSet)
    potions: int = 0
    gear: set[str] = field(default_factory=set)
    #: Pola z pokonanym potworem — odpowiednik odhaczonego checkboxa.
    defeated: set[str] = field(default_factory=set)
    #: Serca, które potworowi jeszcze zostały po naszej ucieczce z jego pola.
    wounded: dict[str, int] = field(default_factory=dict)
    #: Pola, z których zabrano przedmiot / użyto ołtarza / odwiedzono handlarza.
    used: set[str] = field(default_factory=set)
    #: Pola z potworem, którego gracz świadomie omija. Bez tego zbioru symulacja
    #: wpada w livelock: ucieka, wraca po niezbadane pole, znowu ucieka.
    #: Zbiór czyścimy po każdym uleczeniu — z pełnym HP decyzja wygląda inaczej.
    avoided: OrderedSet[str] = field(default_factory=OrderedSet)
    #: Zmapowane pola: klucz pola → widziane krawędzie.
    known: dict[str, KnownCell] = field(default_factory=dict)
    turns: int = 0
    fights: int = 0
    fled: int = 0
    potions_drunk: int = 0


#: Zapis przebiegu rozgrywki — do ręcznego oglądania, gdy coś jest nie tak.
Trace = list


def simulate_run(book: Book, rng: Rng, trace: Trace | None = None) -> SimResult:
    state = PlayerState(
        page=book.start_page,
        hp=book.config.player.start_hp,
        max_hp=book.config.player.max_hp,
        coins=book.config.player.start_coins,
    )

    stuck_reason = ""

    while state.turns < MAX_TURNS:
        page = book.by_number.get(state.page)
        if not isinstance(page, ViewPage):
            stuck_reason = f"strona {state.page} nie jest stroną gry"
            break

        _observe(state, page)
        if trace is not None:
            trace.append(
                f"s.{str(page.page).rjust(3)} pole {cell_key(page.cell)} kier.{page.facing} "
                f"[{page.content.type}] HP {state.hp}/{state.max_hp} ¢{state.coins} "
                f"klucze{{{','.join(str(k) for k in state.keys)}}} "
                f"omija{{{' '.join(state.avoided)}}}"
            )

        if page.content.type == "exit":
            if trace is not None:
                trace.append(">>> WYJŚCIE — wygrana")
            return _result(state, "win", "")

        # 1. Rozwiąż to, co jest na polu (walka, pułapka, przedmiot, ołtarz).
        resolution = _resolve_cell(state, page, rng)
        if resolution == "died":
            if trace is not None:
                trace.append(">>> ŚMIERĆ")
            return _result(state, "death", "")
        if resolution == "retreated":
            continue

        # 2. Napij się, jeśli jest źle.
        if state.hp <= max(3, math.floor(state.max_hp * 0.35)) and state.potions > 0:
            state.potions -= 1
            state.potions_drunk += 1
            state.hp = min(state.max_hp, state.hp + 3)
            state.avoided.clear()

        # 3. Wybierz dokąd iść i zrób jeden krok.
        step = _choose_step(book, state, page)
        if step is None:
            stuck_reason = _describe_deadlock(book, state, page)
            break

        state.page = step
        state.turns += 1

    if state.turns >= MAX_TURNS:
        stuck_reason = stuck_reason or "przekroczony limit ruchów"
    return _result(state, "stuck", stuck_reason)


def _result(state: PlayerState, outcome: str, stuck_reason: str) -> SimResult:
    return SimResult(
        outcome=outcome,
        turns=state.turns,
        hp=state.hp,
        coins=state.coins,
        fights=state.fights,
        fled=state.fled,
        potions_drunk=state.potions_drunk,
        keys_found=len(state.keys),
        score=final_score(state.coins, state.hp) if outcome == "win" else 0,
        stuck_reason=stuck_reason,
    )


def _observe(state: PlayerState, page: ViewPage) -> None:
    """Zapisanie na mapie tego, co widać z bieżącej strony."""
    key = cell_key(page.cell)
    entry = state.known.get(key)
    if entry is not None:
        entry.pages.add(page.page)
    else:
        state.known[key] = KnownCell(pages={page.page}, content=page.content)


# ------------------------------------------------------------------ #
# Rozstrzyganie zawartości pola                                       #
# ------------------------------------------------------------------ #


def _resolve_cell(state: PlayerState, page: ViewPage, rng: Rng) -> str:
    key = cell_key(page.cell)
    content = page.content

    if content.type == "monster":
        if key in state.defeated:
            return "ok"
        assert content.monster is not None
        return _fight_or_flee(state, page, content.monster, rng)

    if content.type == "trap":
        if key in state.used:
            return "ok"
        state.used.add(key)
        state.hp -= content.damage
        return "died" if state.hp <= 0 else "ok"

    if content.type == "item":
        if key in state.used:
            return "ok"
        state.used.add(key)
        item = content.item
        assert item is not None
        if item.kind == "key":
            state.keys.add(item.lock)
        elif item.kind == "potion":
            state.potions += 1
        elif item.kind == "coins":
            state.coins += item.amount
        elif item.kind == "gear":
            state.gear.add(item.id)
            if item.id == "amulet":
                state.max_hp += 3
                state.hp = min(state.max_hp, state.hp + 3)
        return "ok"

    if content.type == "shrine":
        # Ołtarz zużywamy tylko wtedy, gdy naprawdę się przyda —
        # gracz też nie zmarnuje jedynego pełnego leczenia przy 12/12 HP.
        if key in state.used:
            return "ok"
        if state.hp >= state.max_hp - 2:
            return "ok"
        state.used.add(key)
        state.hp = state.max_hp
        state.avoided.clear()
        return "ok"

    if content.type == "merchant":
        # Każda pozycja ma własny checkbox, więc kupujemy je niezależnie —
        # po resztę można wrócić później z pełniejszą sakiewką.
        for i, offer in enumerate(content.offers):
            offer_key = f"{key}#{i}"
            if offer_key in state.used:
                continue

            if state.coins < offer.price:
                continue
            if offer.kind == "gear" and offer.id in state.gear:
                continue
            if offer.kind == "heal" and state.hp > state.max_hp - 4:
                continue
            if offer.kind == "potion" and state.potions >= 2:
                continue

            state.used.add(offer_key)
            state.coins -= offer.price

            if offer.kind == "potion":
                state.potions += 1
            elif offer.kind == "heal":
                state.hp = state.max_hp
                state.avoided.clear()
            else:
                state.gear.add(offer.id)
                if offer.id == "amulet":
                    state.max_hp += 3
                    state.hp = min(state.max_hp, state.hp + 3)
        return "ok"

    return "ok"


def _fight_or_flee(state: PlayerState, page: ViewPage, monster: Monster, rng: Rng) -> str:
    """
    Decyzja o walce i sama walka.

    Gracz widzi na stronie serca potwora i cały pasek k6, więc potrafi oszacować
    koszt — symulator korzysta dokładnie z tej samej wiedzy.

    Uciec można w dowolnej rundzie, płacąc stałe FLEE_COST HP. Odhaczone serca
    zostają odhaczone, bo w wydrukowanej książeczce gracz skreśla je długopisem
    i nikt tego nie cofnie. To celowo czyni ucieczkę realną taktyką: bez niej
    jedna zła seria rzutów oznaczała pewną śmierć, a w grze bez zapisu stanu
    jest to po prostu niesprawiedliwe.
    """
    key = cell_key(page.cell)
    back = next((e for e in page.exits if e.move == "back"), None)

    def retreat() -> str:
        state.fled += 1
        state.avoided.add(key)
        state.hp -= FLEE_COST
        if state.hp <= 0:
            return "died"
        if back is None:
            return "ok"
        state.page = back.page
        state.turns += 1
        return "retreated"

    hearts = state.wounded.get(key, monster.hearts)
    cost = expected_cost(monster) * (hearts / monster.hearts)

    # Przed pierwszym ciosem: jeśli nas nie stać, wycofujemy się bez walki.
    if state.hp <= cost * 1.5 + 2 and key not in state.avoided and back is not None:
        return retreat()

    state.fights += 1
    shield_used = False
    worst_blow = max(o.hp if o.kind == "damage" else 0 for o in monster.strip)

    while hearts > 0:
        outcome = monster.strip[rng.int(6)]

        if outcome.kind == "damage":
            if "tarcza" in state.gear and not shield_used:
                shield_used = True
            else:
                state.hp -= outcome.hp
            if state.hp <= 0:
                state.wounded[key] = hearts
                return "died"
        elif outcome.kind == "hit":
            hearts -= outcome.hearts + (
                1 if "ostrzalka" in state.gear and outcome.hearts == 2 else 0
            )

        # Zwiewamy, gdy kolejny cios mógłby nas dobić, a ucieczka jeszcze nie.
        if hearts > 0 and state.hp <= worst_blow and state.hp > FLEE_COST and back is not None:
            state.wounded[key] = hearts
            return retreat()

    state.wounded.pop(key, None)
    state.defeated.add(key)
    state.avoided.discard(key)
    state.coins += monster.loot
    return "ok"


# ------------------------------------------------------------------ #
# Nawigacja po mapie, którą gracz sam narysował                       #
# ------------------------------------------------------------------ #

GoalTest = Callable[[ViewPage, PlayerState], bool]


def _choose_step(book: Book, state: PlayerState, page: ViewPage) -> int | None:
    """
    Krok w stronę najbliższego sensownego celu. Cele, w kolejności ważności:
    wyjście (gdy już je widzieliśmy), potrzebny klucz, leczenie przy niskim HP,
    a domyślnie — najbliższe niezbadane pole.
    """
    goals = _rank_goals(state)

    for is_goal in goals:
        path = _search_path(book, state, page, is_goal)
        if path is not None:
            return path

    # Nic nie da się osiągnąć z omijanymi potworami — trzeba się przez nie przebić.
    if len(state.avoided) > 0:
        state.avoided.clear()
        for is_goal in goals:
            path = _search_path(book, state, page, is_goal)
            if path is not None:
                return path

    return None


def _rank_goals(state: PlayerState) -> list[GoalTest]:
    seen_exit = any(c.content.type == "exit" for c in state.known.values())
    hurt = state.hp < state.max_hp * 0.5

    goals: list[GoalTest] = []

    if seen_exit:
        goals.append(lambda p, s: p.content.type == "exit")

    if hurt:

        def healing(p: ViewPage, s: PlayerState) -> bool:
            if cell_key(p.cell) in s.used:
                return False
            if p.content.type == "shrine" and s.hp < s.max_hp - 2:
                return True
            return (
                p.content.type == "item"
                and p.content.item is not None
                and p.content.item.kind == "potion"
            )

        goals.append(healing)

    # Klucze, których jeszcze nie mamy, a już wiemy gdzie leżą.
    goals.append(
        lambda p, s: p.content.type == "item"
        and p.content.item is not None
        and p.content.item.kind == "key"
        and p.content.item.lock not in s.keys
    )

    # Cokolwiek wartościowego, co da się *teraz* wykorzystać. Warunek "da się
    # teraz" jest istotny: ołtarz przy pełnym HP i handlarz bez monet zostają
    # nieodhaczone, więc bez tego gracz w kółko do nich wracał i nic nie robił.
    def usable_now(p: ViewPage, s: PlayerState) -> bool:
        if p.content.type == "merchant":
            return _has_affordable_offer(p, s)
        if cell_key(p.cell) in s.used:
            return False
        if p.content.type == "item":
            return True
        if p.content.type == "shrine":
            return s.hp < s.max_hp - 2
        return False

    goals.append(usable_now)

    # Niezbadana strona — podstawowy tryb eksploracji.
    goals.append(lambda p, s: cell_key(p.cell) not in s.known)

    # Ostatnia deska ratunku: widok tego samego pola, którego jeszcze nie oglądaliśmy.
    def unseen_view(p: ViewPage, s: PlayerState) -> bool:
        entry = s.known.get(cell_key(p.cell))
        return entry is None or p.page not in entry.pages

    goals.append(unseen_view)

    # Żaden cel nie może stać na polu omijanego potwora — trasa i tak by się urwała.
    return [
        (lambda p, s, g=is_goal: g(p, s) and not _is_avoided(s, p)) for is_goal in goals
    ]


def _search_path(
    book: Book, state: PlayerState, from_page: ViewPage, is_goal: GoalTest
) -> int | None:
    """
    BFS po grafie stron do najbliższego celu; zwraca *pierwszy krok* trasy.

    Planowanie prowadzi *przez* pola z żywym potworem — gracz zakłada, że jak
    tam dojdzie, to się zbije. Wyjątkiem są potwory świadomie omijane: przez nie
    trasy nie prowadzimy w ogóle, inaczej plan i tak by się nie wykonał.
    """
    seen = {from_page.page}
    queue: list[tuple[int, int | None]] = [(from_page.page, None)]

    head = 0
    while head < len(queue):
        current, first = queue[head]
        head += 1
        node = book.by_number.get(current)
        if not isinstance(node, ViewPage):
            continue

        if first is not None and is_goal(node, state):
            return first
        # Z pola omijanego potwora nie idziemy dalej — dopuszczamy je tylko jako
        # punkt, do którego można cofnąć się plecami.
        if first is not None and _is_avoided(state, node):
            continue

        for exit_ in _available_exits(state, node):
            if exit_.page in seen:
                continue
            seen.add(exit_.page)
            queue.append((exit_.page, first if first is not None else exit_.page))

    return None


def _has_affordable_offer(page: ViewPage, state: PlayerState) -> bool:
    """
    Czy u tego handlarza jest jeszcze coś, co gracza stać i co mu się przyda.
    Warunek "przyda się" jest konieczny — bez niego niewykupiona, niepotrzebna
    pozycja robiła się wiecznym celem i gracz krążył wokół straganu.
    """
    if page.content.type != "merchant":
        return False

    for i, offer in enumerate(page.content.offers):
        if f"{cell_key(page.cell)}#{i}" in state.used:
            continue
        if state.coins < offer.price:
            continue
        if offer.kind == "gear":
            if offer.id not in state.gear:
                return True
            continue
        if offer.kind == "heal":
            if state.hp <= state.max_hp - 4:
                return True
            continue
        if state.potions < 2:
            return True

    return False


def _is_avoided(state: PlayerState, page: ViewPage) -> bool:
    key = cell_key(page.cell)
    return page.content.type == "monster" and key not in state.defeated and key in state.avoided


def _available_exits(state: PlayerState, page: ViewPage) -> list[PageExit]:
    """Zamknięte drzwi bez pasującego klucza to jedyna twarda blokada w planowaniu."""
    return [e for e in page.exits if e.lock is None or e.lock in state.keys]


def _describe_deadlock(book: Book, state: PlayerState, page: ViewPage) -> str:
    missing = [lock.id for lock in book.plan.locks if lock.id not in state.keys]
    if missing:
        return f"brak klucza {','.join(str(m) for m in missing)} i nie ma dokąd iść"
    return f"brak celu ze strony {page.page}"


# ------------------------------------------------------------------ #
# Wiele przebiegów                                                    #
# ------------------------------------------------------------------ #


def trace_run(
    book: Book, outcome: str, seed: int = 1, attempts: int = 500
) -> tuple[SimResult, Trace] | None:
    """Pierwszy przebieg o zadanym wyniku, razem z zapisem — narzędzie do debugowania."""
    rng = create_rng(seed)
    for _ in range(attempts):
        trace: Trace = []
        result = simulate_run(book, rng, trace)
        if result.outcome == outcome:
            return result, trace
    return None


def simulate(book: Book, runs: int, seed: int = 1) -> SimStats:
    rng = create_rng(seed)
    results = [simulate_run(book, rng) for _ in range(runs)]

    wins = [r for r in results if r.outcome == "win"]
    deaths = [r for r in results if r.outcome == "death"]
    stuck = [r for r in results if r.outcome == "stuck"]

    hp_histogram: dict[int, int] = {}
    for r in wins:
        hp_histogram[r.hp] = hp_histogram.get(r.hp, 0) + 1

    stuck_reasons: dict[str, int] = {}
    for r in stuck:
        stuck_reasons[r.stuck_reason] = stuck_reasons.get(r.stuck_reason, 0) + 1

    return SimStats(
        runs=runs,
        wins=len(wins),
        deaths=len(deaths),
        stuck=len(stuck),
        win_rate=len(wins) / runs,
        median_turns=_median([r.turns for r in results]),
        median_hp_on_win=_median([r.hp for r in wins]),
        median_score=_median([r.score for r in wins]),
        score_range=(
            (0, 0)
            if not wins
            else (min(r.score for r in wins), max(r.score for r in wins))
        ),
        avg_fights=_average([r.fights for r in results]),
        avg_fled=_average([r.fled for r in results]),
        hp_histogram=hp_histogram,
        stuck_reasons=stuck_reasons,
    )


def _median(values: Sequence[int]) -> int:
    if not values:
        return 0
    ordered = sorted(values)
    return ordered[len(ordered) // 2]


def _average(values: Sequence[int]) -> float:
    return 0.0 if not values else sum(values) / len(values)
