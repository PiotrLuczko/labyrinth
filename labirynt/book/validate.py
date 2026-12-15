"""
Walidacja gotowej książeczki.

Błąd w numeracji albo zerwany odsyłacz wychodzi na jaw dopiero po wydruku
i pocięciu kartek, więc build musi się wywalić tutaj, a nie u gracza.
Wszystkie sprawdzenia działają na `Book` — czyli na tym samym, co idzie
do PDF-a, nie na pośrednich strukturach.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from ..maze.grid import cell_key, opposite, same_cell
from ..util import OrderedSet
from .book import Book, EndPage, Page, ViewPage
from .views import view_id


@dataclass(frozen=True, slots=True)
class Issue:
    severity: str  # 'error' | 'warning'
    check: str
    message: str


@dataclass(slots=True)
class Reachability:
    #: Numery stron osiągalnych ze startu przy jakimkolwiek zestawie kluczy.
    pages: OrderedSet[int]
    #: Najkrótsza liczba przejść stron od startu do zwycięstwa; -1 gdy nieosiągalne.
    shortest_win: int
    #: Numery zamków, których klucz da się zdobyć.
    keys_obtainable: OrderedSet[int]
    #: Ścieżka wygrywająca jako lista numerów stron.
    win_path: list[int] = field(default_factory=list)


def validate_book(book: Book) -> tuple[list[Issue], Reachability]:
    issues: list[Issue] = []
    reachability = _explore(book)

    _check_link_targets(book, issues)
    _check_reachability(book, reachability, issues)
    _check_solvable(book, reachability, issues)
    _check_reversibility(book, issues)
    _check_art_matches_exits(book, issues)
    _check_numbering(book, issues)
    _check_views_per_cell(book, issues)
    _check_content(book, issues)

    return issues, reachability


def view_pages(book: Book) -> list[ViewPage]:
    return [p for p in book.pages if isinstance(p, ViewPage)]


# ------------------------------------------------------------------ #
# Przeszukiwanie: stan gracza to (strona, zestaw kluczy)              #
# ------------------------------------------------------------------ #


def _explore(book: Book) -> Reachability:
    lock_ids = [lock.id for lock in book.plan.locks]
    bit = {lock_id: 1 << i for i, lock_id in enumerate(lock_ids)}

    start = book.start_page
    start_keys = _keys_gained_on(book.by_number.get(start), bit)

    queue: list[tuple[int, int, int]] = [(start, start_keys, 0)]
    seen: dict[tuple[int, int], tuple[int, int] | None] = {(start, start_keys): None}

    pages: OrderedSet[int] = OrderedSet([start])
    keys_obtainable: OrderedSet[int] = OrderedSet()
    for lock_id in lock_ids:
        if start_keys & bit[lock_id]:
            keys_obtainable.add(lock_id)

    win_state: tuple[int, int] | None = None
    shortest_win = -1

    head = 0
    while head < len(queue):
        page_number, keys, steps = queue[head]
        head += 1
        current = book.by_number.get(page_number)
        if current is None:
            continue

        if current.kind == "victory":
            if shortest_win == -1:
                shortest_win = steps
                win_state = (page_number, keys)
            continue
        if current.kind == "death":
            continue

        for nxt in _next_pages(book, current, keys, bit):
            target = book.by_number.get(nxt)
            gained = keys | _keys_gained_on(target, bit)
            state = (nxt, gained)
            if state in seen:
                continue

            seen[state] = (page_number, keys)
            pages.add(nxt)
            for lock_id in lock_ids:
                if gained & bit[lock_id]:
                    keys_obtainable.add(lock_id)
            queue.append((nxt, gained, steps + 1))

    return Reachability(
        pages=pages,
        shortest_win=shortest_win,
        keys_obtainable=keys_obtainable,
        win_path=_rebuild_path(seen, win_state) if win_state else [],
    )


def _next_pages(book: Book, page: Page, keys: int, bit: dict[int, int]) -> list[int]:
    """Strony osiągalne z danej strony przy danym zestawie kluczy."""
    if not isinstance(page, ViewPage):
        return []

    result = [
        exit_.page
        for exit_ in page.exits
        if exit_.lock is None or (keys & bit.get(exit_.lock, 0)) != 0
    ]

    if page.content.type == "exit":
        result.append(book.victory_page)
    return result


def _keys_gained_on(page: Page | None, bit: dict[int, int]) -> int:
    if page is None or not isinstance(page, ViewPage):
        return 0
    content = page.content
    if content.type != "item" or content.item is None or content.item.kind != "key":
        return 0
    return bit.get(content.item.lock, 0)


def _rebuild_path(
    seen: dict[tuple[int, int], tuple[int, int] | None], end: tuple[int, int]
) -> list[int]:
    path: list[int] = []
    cursor: tuple[int, int] | None = end
    while cursor is not None:
        path.append(cursor[0])
        cursor = seen.get(cursor)
    path.reverse()
    return path


# ------------------------------------------------------------------ #
# Poszczególne sprawdzenia                                            #
# ------------------------------------------------------------------ #


def _check_link_targets(book: Book, issues: list[Issue]) -> None:
    for page in view_pages(book):
        for exit_ in page.exits:
            if exit_.page not in book.by_number:
                issues.append(
                    Issue(
                        "error",
                        "odsyłacze",
                        f"Strona {page.page} odsyła do nieistniejącej strony {exit_.page}.",
                    )
                )

    for special in (book.victory_page, book.death_page, book.start_page):
        if special not in book.by_number:
            issues.append(
                Issue(
                    "error",
                    "odsyłacze",
                    f"Strona specjalna {special} nie istnieje w książeczce.",
                )
            )


def _check_reachability(book: Book, reach: Reachability, issues: list[Issue]) -> None:
    for page in book.pages:
        if page.kind != "death" and page.page not in reach.pages:
            issues.append(
                Issue(
                    "error",
                    "osiągalność",
                    f"Strona {page.page} jest nieosiągalna ze startu — martwy papier.",
                )
            )


def _check_solvable(book: Book, reach: Reachability, issues: list[Issue]) -> None:
    if len(book.plan.locks) < book.config.content.keys:
        issues.append(
            Issue(
                "warning",
                "zamki",
                f"Udało się postawić tylko {len(book.plan.locks)} z "
                f"{book.config.content.keys} zamków — "
                "labirynt ma za mało mostów. Zmniejsz braidRatio albo zmień ziarno.",
            )
        )

    if reach.shortest_win < 0:
        issues.append(
            Issue(
                "error",
                "przechodzalność",
                "Nie da się dojść do wyjścia — gra jest nie do ukończenia.",
            )
        )

    for lock in book.plan.locks:
        if lock.id not in reach.keys_obtainable:
            issues.append(
                Issue("error", "przechodzalność", f"Klucz {lock.id} jest nie do zdobycia.")
            )

    # Drzwi bez klucza albo klucz bez drzwi to zawsze błąd rozmieszczenia.
    door_locks: OrderedSet[int] = OrderedSet(lock.id for lock in book.plan.locks)
    key_locks: OrderedSet[int] = OrderedSet(
        p.content.item.lock
        for p in view_pages(book)
        if p.content.type == "item"
        and p.content.item is not None
        and p.content.item.kind == "key"
    )

    for lock_id in door_locks:
        if lock_id not in key_locks:
            issues.append(
                Issue("error", "zamki", f"Drzwi {lock_id} nie mają nigdzie pasującego klucza.")
            )
    for lock_id in key_locks:
        if lock_id not in door_locks:
            issues.append(
                Issue("warning", "zamki", f"Klucz {lock_id} nie otwiera żadnych drzwi.")
            )


def _check_reversibility(book: Book, issues: list[Issue]) -> None:
    """
    Symetria przejść: jeśli ze strony A wchodzę do pola obok, to zawróciwszy
    muszę móc wrócić dokładnie tam, skąd przyszedłem. Asymetria oznaczałaby
    ścianę widzianą tylko z jednej strony.
    """
    by_id = {p.id: p for p in view_pages(book)}

    for page in view_pages(book):
        for exit_ in page.exits:
            if exit_.move == "back":
                continue

            target = book.by_number.get(exit_.page)
            if not isinstance(target, ViewPage):
                continue

            turned = by_id.get(view_id(target.cell, opposite(exit_.dir)))
            if turned is None:
                issues.append(
                    Issue(
                        "error",
                        "odwracalność",
                        f"Ze strony {page.page} da się wejść na {exit_.page}, "
                        "ale nie ma widoku po zawróceniu.",
                    )
                )
                continue

            back_home = next(
                (
                    e
                    for e in turned.exits
                    if e.move == "forward" and e.dir == opposite(exit_.dir)
                ),
                None,
            )
            back_target = book.by_number.get(back_home.page) if back_home else None

            if not isinstance(back_target, ViewPage) or not same_cell(
                back_target.cell, page.cell
            ):
                issues.append(
                    Issue(
                        "error",
                        "odwracalność",
                        f"Przejście {page.page} → {exit_.page} jest jednokierunkowe — "
                        "nie da się wrócić.",
                    )
                )


def _check_art_matches_exits(book: Book, issues: list[Issue]) -> None:
    """
    Rysunek i strzałki muszą mówić to samo.

    Gracz podejmuje decyzję patrząc na obrazek: widzi otwór po lewej, więc idzie
    w lewo. Gdyby perspektywa pokazała przejście, którego nie ma w wyjściach
    (albo odwrotnie), strona kłamałaby — a wychodzi to dopiero przy stole.
    Oba opisy powstają z tej samej krawędzi labiryntu, więc rozjazd oznacza błąd
    w kodzie, nie w danych.
    """
    for page in view_pages(book):
        drawn = [side for side in ("forward", "left", "right") if page.sight.side(side) != "wall"]
        offered = [e.move for e in page.exits if e.move != "back"]

        for side in drawn:
            if side not in offered:
                issues.append(
                    Issue(
                        "error",
                        "rysunek",
                        f"Strona {page.page}: rysunek pokazuje przejście ({side}), "
                        "ale nie ma tam strzałki.",
                    )
                )
        for move in offered:
            if move not in drawn:
                issues.append(
                    Issue(
                        "error",
                        "rysunek",
                        f"Strona {page.page}: jest strzałka ({move}), "
                        "ale rysunek pokazuje w tym miejscu ścianę.",
                    )
                )

        # Numer zamka na strzałce ma zgadzać się z numerem narysowanym na drzwiach.
        for exit_ in page.exits:
            if exit_.move == "back":
                continue
            drawn_lock = page.sight.locks.get(exit_.move)
            if drawn_lock != exit_.lock:
                issues.append(
                    Issue(
                        "error",
                        "rysunek",
                        f"Strona {page.page}: strzałka ({exit_.move}) mówi o zamku "
                        f"{exit_.lock if exit_.lock is not None else 'brak'}, "
                        f"a rysunek o {drawn_lock if drawn_lock is not None else 'brak'}.",
                    )
                )


def _check_numbering(book: Book, issues: list[Issue]) -> None:
    minimum = book.config.numbering.min_link_distance

    for page in view_pages(book):
        for exit_ in page.exits:
            distance = abs(page.page - exit_.page)
            if distance < minimum:
                issues.append(
                    Issue(
                        "warning",
                        "numeracja",
                        f"Strony {page.page} i {exit_.page} są połączone i leżą blisko "
                        f"siebie ({distance} < {minimum}) — gracz podejrzy dalszy ciąg.",
                    )
                )

    numbers = sorted(p.page for p in book.pages)
    for i, number in enumerate(numbers):
        if number != i + 1:
            issues.append(
                Issue(
                    "error",
                    "numeracja",
                    f"Numery stron nie tworzą ciągu 1..{len(numbers)} (błąd przy {number}).",
                )
            )
            break


def _check_views_per_cell(book: Book, issues: list[Issue]) -> None:
    """Widok (pole, kierunek) ma istnieć dokładnie wtedy, gdy da się w nim stanąć."""
    existing = {p.id for p in view_pages(book)}

    for cell in book.grid.cells():
        for direction in (0, 1, 2, 3):
            standable = (
                book.grid.edge(cell, direction).kind != "wall"
                or book.grid.edge(cell, opposite(direction)).kind != "wall"
            )
            present = view_id(cell, direction) in existing

            if standable and not present:
                issues.append(
                    Issue(
                        "warning",
                        "widoki",
                        f"Brakuje widoku pola {cell_key(cell)} w kierunku {direction}, "
                        "choć gracz mógłby tam stanąć.",
                    )
                )
            if not standable and present:
                issues.append(
                    Issue(
                        "error",
                        "widoki",
                        f"Widok pola {cell_key(cell)} w kierunku {direction} istnieje, "
                        "choć nie da się tak stanąć.",
                    )
                )


def _check_content(book: Book, issues: list[Issue]) -> None:
    starts = [p for p in view_pages(book) if p.content.type == "start"]
    exits = [p for p in view_pages(book) if p.content.type == "exit"]

    if not starts:
        issues.append(Issue("error", "treść", "Brak pola startowego."))
    if not exits:
        issues.append(Issue("error", "treść", "Brak wyjścia z labiryntu."))

    start_page = book.by_number.get(book.start_page)
    if isinstance(start_page, ViewPage) and start_page.content.type != "start":
        issues.append(
            Issue("error", "treść", "Strona startowa nie stoi na polu startowym.")
        )

    # Potwór na polu startowym oznaczałby walkę przed przeczytaniem zasad.
    for page in view_pages(book):
        if page.content.type == "monster" and same_cell(page.cell, book.plan.start):
            issues.append(Issue("error", "treść", "Na polu startowym stoi potwór."))


def format_issues(issues: list[Issue]) -> str:
    if not issues:
        return "Bez zastrzeżeń."
    return "\n".join(
        f"{'✗' if i.severity == 'error' else '!'} [{i.check}] {i.message}" for i in issues
    )


__all__ = [
    "EndPage",
    "Issue",
    "Reachability",
    "format_issues",
    "validate_book",
    "view_pages",
]
