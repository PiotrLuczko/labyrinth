"""
Parametryczny rysunek korytarza w perspektywie jednopunktowej.

Rysunek powstaje z tego samego opisu widoku (`Sight`), z którego biorą się
strzałki na stronie, więc obrazek nie może się rozjechać z labiryntem —
otwór narysowany po lewej to zawsze przejście, w które da się skręcić.

Dwie decyzje o wyglądzie, obie skopiowane z pierwowzoru:

 1. **Sufitu nie rysujemy.** Zostaje biały. Cieniowane są tylko ściany boczne
    i podłoga, przez co kadr się nie zamyka i strona nie robi się ciężka.
 2. **Punkt zbiegu leży powyżej środka.** Patrzymy lekko w dół, więc podłogi
    widać więcej niż sufitu — to ta „inna perspektywa", która sprawia, że
    korytarz wygląda na korytarz, a nie na tunel widziany dokładnie na wprost.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from ..book.views import Sight
from ..util import js_round, num

VIEW_WIDTH = 300
VIEW_HEIGHT = 216

#: Punkt zbiegu — podniesiony ponad środek kadru, stąd widok lekko z góry.
VANISHING_X = VIEW_WIDTH / 2
VANISHING_Y = VIEW_HEIGHT * 0.36

#: Jak daleko ku punktowi zbiegu leży ściana zamykająca pole gracza.
#:
#: Przy 0.7 ściana na wprost zajmowała ledwie 90 z 300 jednostek szerokości.
#: Gdy oba boki były otwarte, w kadrze zostawał wąski pasek muru i dużo bieli —
#: scena traciła ciężar. Bliższa ściana daje większą płaszczyznę na wprost,
#: czytelniejszy tunel w głąb i więcej muru widocznego zza sylwetki potwora.
DEPTH_FAR = 0.58

STROKE = 1.4


@dataclass(frozen=True, slots=True)
class Rect:
    x1: float
    y1: float
    x2: float
    y2: float


FRAME = Rect(0, 0, VIEW_WIDTH, VIEW_HEIGHT)


def _depth(t: float) -> Rect:
    """Prostokąt oddalony o `t` w stronę punktu zbiegu — interpolacja zachowuje osie."""
    return Rect(
        x1=FRAME.x1 + (VANISHING_X - FRAME.x1) * t,
        y1=FRAME.y1 + (VANISHING_Y - FRAME.y1) * t,
        x2=FRAME.x2 + (VANISHING_X - FRAME.x2) * t,
        y2=FRAME.y2 + (VANISHING_Y - FRAME.y2) * t,
    )


FAR = _depth(DEPTH_FAR)

Point = tuple[float, float]


def _r(value: float) -> str:
    """Współrzędna zaokrąglona do jednego miejsca — tak jak w pierwowzorze."""
    return num(js_round(value * 10) / 10)


def _poly(points: list[Point], fill: str) -> str:
    pts = " ".join(f"{_r(x)},{_r(y)}" for x, y in points)
    return f'<polygon points="{pts}" fill="{fill}"/>'


def _line(x1: float, y1: float, x2: float, y2: float, width: float = STROKE) -> str:
    return (
        f'<line x1="{_r(x1)}" y1="{_r(y1)}" x2="{_r(x2)}" y2="{_r(y2)}" stroke="#111" '
        f'stroke-width="{num(width)}"/>'
    )


def _rect(r: Rect, width: float = STROKE) -> str:
    return (
        f'<rect x="{_r(r.x1)}" y="{_r(r.y1)}" width="{_r(r.x2 - r.x1)}" '
        f'height="{_r(r.y2 - r.y1)}" fill="none" stroke="#111" stroke-width="{num(width)}"/>'
    )


def _wall_quad(side: str) -> list[Point]:
    """
    Pole gracza to **jedno pudełko** — od krawędzi kadru do ściany na wprost.

    Wcześniej dzieliłem je na dwa odcinki i wycinałem zakręt tylko w dalszej
    połowie ściany. To był błąd u źródła: w siatce labiryntu przejście w bok
    zajmuje całą szerokość pola, więc znika cała ściana, a nie jej połowa.
    Podział na odcinki produkował wiszące fragmenty muru, poziome „belki"
    na styku odcinków i wąską białą szparę zamiast korytarza na wprost.

    Sufitu nie rysujemy — zostaje biel papieru.
    """
    outer_x = FRAME.x1 if side == "left" else FRAME.x2
    far_x = FAR.x1 if side == "left" else FAR.x2

    return [
        (outer_x, FRAME.y1),
        (far_x, FAR.y1),
        (far_x, FAR.y2),
        (outer_x, FRAME.y2),
    ]


FLOOR_QUAD: list[Point] = [
    (FRAME.x1, FRAME.y2),
    (FAR.x1, FAR.y2),
    (FAR.x2, FAR.y2),
    (FRAME.x2, FRAME.y2),
]


def _wall_edges(side: str) -> str:
    """
    Kreską znaczymy wyłącznie prawdziwe krawędzie świata: styk ściany z pustką
    nad nią i styk ściany z posadzką. Tam, gdzie powierzchnia biegnie dalej bez
    przerwy, kreski nie ma — i stąd bierze się brak belki nad zakrętem oraz nad
    korytarzem idącym prosto. To jedna zasada zamiast trzech wyjątków.
    """
    q = _wall_quad(side)
    return _line(q[0][0], q[0][1], q[1][0], q[1][1]) + _line(
        q[3][0], q[3][1], q[2][0], q[2][1]
    )


def _side_passage(side: str, kind: str, lock: int | None) -> str:
    """
    Zakręt: przez brakującą ścianę widać sąsiednie pole.

    Widać dokładnie dwie rzeczy i obie są ciągami dalszymi tego, co gracz ma pod
    nogami i przed sobą: posadzkę (ten sam gradient, ta sama wysokość) oraz mur
    sąsiedniego pola w tym samym pasie, w którym stoi ściana na wprost. Dlatego
    kamienie po obu stronach układają się w jedną linię — tak wygląda skrzyżowanie.
    """
    quad = _wall_quad(side)
    if kind == "door":
        return _side_door(quad, lock)

    clip = "zakret-l" if side == "left" else "zakret-p"
    outer_x = FRAME.x1 if side == "left" else FRAME.x2
    far_x = FAR.x1 if side == "left" else FAR.x2
    x1 = min(outer_x, far_x) - 2
    x2 = max(outer_x, far_x) + 2

    floor = (
        f'<rect x="{_r(x1)}" y="{_r(FAR.y2)}" width="{_r(x2 - x1)}" '
        f'height="{_r(FRAME.y2 - FAR.y2)}" fill="url(#podloga)"/>'
    )

    wall = (
        f'<rect x="{_r(x1)}" y="{_r(FAR.y1)}" width="{_r(x2 - x1)}" '
        f'height="{_r(FAR.y2 - FAR.y1)}" fill="#f0f0f0"/>'
        + _stone_courses(x1, x2, FAR.y1, FAR.y2)
        + _line(x1, FAR.y2, x2, FAR.y2)
        + _line(x1, FAR.y1, x2, FAR.y1)
    )

    # Jedyne pionowe naroże: tam, gdzie mur sąsiedniego pola styka się ze ścianą
    # na wprost. Przy krawędzi kadru naroża nie ma, bo ściany tam po prostu nie ma.
    corner = _line(far_x, FAR.y1, far_x, FAR.y2)

    return f'<g clip-path="url(#{clip})">{floor}{wall}</g>{corner}'


def _stone_courses(x1: float, x2: float, y1: float, y2: float) -> str:
    """Układ kamieni — wspólny dla ściany na wprost i tej widzianej przez zakręt."""
    height = y2 - y1
    width = x2 - x1

    courses = "".join(
        _line(x1, y1 + height * i / 4, x2, y1 + height * i / 4, 0.8) for i in (1, 2, 3)
    )

    joints = ""
    for row in (0, 1, 2, 3):
        top = y1 + height * row / 4
        bottom = y1 + height * (row + 1) / 4
        offset = 0.34 if row % 2 == 0 else 0.5
        joints += "".join(
            _line(x1 + width * f, top, x1 + width * f, bottom, 0.8)
            for f in (offset - 0.33, offset, offset + 0.33)
            if 0.05 < f < 0.95
        )

    return courses + joints


def _side_door(quad: list[Point], lock: int | None) -> str:
    """
    Drzwi w bocznej ścianie.

    Ściana pozostaje na miejscu — drzwi to skrzydło narysowane *na niej*, a nie
    zamiast niej. Współrzędne (u, v) biegną wzdłuż ściany i w dół, więc skos
    perspektywy załatwia zwykła interpolacja po jej narożnikach.
    """

    def at(u: float, v: float) -> Point:
        top = (
            quad[0][0] + (quad[1][0] - quad[0][0]) * u,
            quad[0][1] + (quad[1][1] - quad[0][1]) * u,
        )
        bottom = (
            quad[3][0] + (quad[2][0] - quad[3][0]) * u,
            quad[3][1] + (quad[2][1] - quad[3][1]) * u,
        )
        return (top[0] + (bottom[0] - top[0]) * v, top[1] + (bottom[1] - top[1]) * v)

    jamb = [at(0.3, 0.16), at(0.8, 0.16), at(0.8, 1), at(0.3, 1)]
    leaf = [at(0.35, 0.22), at(0.75, 0.22), at(0.75, 1), at(0.35, 1)]

    planks = ""
    for u in (0.45, 0.55, 0.65):
        a = at(u, 0.24)
        b = at(u, 0.98)
        planks += _line(a[0], a[1], b[0], b[1], 0.8)

    bands = ""
    for v in (0.42, 0.8):
        a = at(0.36, v)
        b = at(0.74, v)
        bands += _line(a[0], a[1], b[0], b[1], 1.2)

    handle = at(0.7, 0.62)
    badge_at = at(0.55, 0.45)
    badge = (
        ""
        if lock is None
        else f'<circle cx="{_r(badge_at[0])}" cy="{_r(badge_at[1])}" r="9" fill="#111"/>'
        f'<text x="{_r(badge_at[0])}" y="{_r(badge_at[1] + 3.6)}" text-anchor="middle" '
        f'font-size="12" font-weight="700" fill="#fff">{lock}</text>'
    )

    return (
        _poly(jamb, "#cfcfcf")
        + _poly_outline(jamb)
        + _poly(leaf, "#f7f7f7")
        + _poly_outline(leaf)
        + planks
        + bands
        + f'<circle cx="{_r(handle[0])}" cy="{_r(handle[1])}" r="2.8" fill="#fff" stroke="#111" '
        'stroke-width="1.4"/>'
        + badge
    )


def _poly_outline(points: list[Point], width: float = STROKE) -> str:
    pts = " ".join(f"{_r(x)},{_r(y)}" for x, y in points)
    return f'<polygon points="{pts}" fill="none" stroke="#111" stroke-width="{num(width)}"/>'


def _end_wall(r: Rect) -> str:
    """Ściana na wprost: jasna płaszczyzna z układem kamieni."""
    return (
        f'<rect x="{_r(r.x1)}" y="{_r(r.y1)}" width="{_r(r.x2 - r.x1)}" '
        f'height="{_r(r.y2 - r.y1)}" fill="#f0f0f0"/>'
        + _stone_courses(r.x1, r.x2, r.y1, r.y2)
        + _rect(r)
    )


def _toward(r: Rect, t: float) -> Rect:
    """Prostokąt cofnięty o `t` w stronę punktu zbiegu — działa dla dowolnego pierścienia."""
    return Rect(
        x1=r.x1 + (VANISHING_X - r.x1) * t,
        y1=r.y1 + (VANISHING_Y - r.y1) * t,
        x2=r.x2 + (VANISHING_X - r.x2) * t,
        y2=r.y2 + (VANISHING_Y - r.y2) * t,
    )


#: Ile dalszych odcinków dorysowujemy, gdy korytarz biegnie prosto.
OPEN_SEGMENTS = 3


def _end_opening(r: Rect) -> str:
    """
    Korytarz biegnie dalej prosto.

    Nie zamykamy go niczym — żadnego prostokąta na końcu. Wcześniej stała tam
    najciemniejsza plama rysunku i to ona kończyła korytarz, zamiast go otwierać:
    oko czytało ją jako przeszkodę, a nie jako dal. Teraz zamiast plamy jest
    kilka kolejnych odcinków zbiegających się do punktu zbiegu, a najgłębszy
    zostaje bielą papieru — korytarz po prostu ucieka poza zasięg wzroku.

    Ściany są cieniowane we współrzędnych rysunku, nie każdego wielokąta
    z osobna, więc kolejne odcinki nie zostawiają po sobie widocznych szwów.
    """
    rings = [r]
    for _ in range(OPEN_SEGMENTS):
        rings.append(_toward(rings[-1], 0.34))

    parts: list[str] = []

    for i in range(len(rings) - 1):
        near = rings[i]
        far = rings[i + 1]

        parts.append(
            _poly(
                [(near.x1, near.y1), (far.x1, far.y1), (far.x1, far.y2), (near.x1, near.y2)],
                "url(#sciana-l)",
            )
        )
        parts.append(
            _poly(
                [(near.x2, near.y1), (far.x2, far.y1), (far.x2, far.y2), (near.x2, near.y2)],
                "url(#sciana-p)",
            )
        )
        parts.append(
            _poly(
                [(near.x1, near.y2), (far.x1, far.y2), (far.x2, far.y2), (near.x2, near.y2)],
                "url(#podloga)",
            )
        )

    # Żadnych obrysów pierścieni: ani belki u góry, ani progu na dole. Korytarz
    # idzie dalej bez przerwy, więc jedyne kreski to cztery naroża biegnące
    # nieprzerwanie do punktu zbiegu.
    deepest = rings[-1]
    corners = (
        _line(r.x1, r.y1, deepest.x1, deepest.y1)
        + _line(r.x2, r.y1, deepest.x2, deepest.y1)
        + _line(r.x1, r.y2, deepest.x1, deepest.y2)
        + _line(r.x2, r.y2, deepest.x2, deepest.y2)
    )

    return "".join(parts) + corners


def _end_door(r: Rect, lock: int | None, show_lock: bool) -> str:
    """
    Drzwi z numerem zamka — ten sam numer nosi pasujący klucz.

    Numer rysujemy tylko wtedy, gdy na środku kadru nic nie stoi: sylwetka
    potwora czy przedmiotu i tak by go zasłoniła, a wystający zza niej krążek
    wygląda na błąd. Gracz nic nie traci — ten sam numer stoi przy strzałce.
    """
    width = r.x2 - r.x1
    height = r.y2 - r.y1

    door_w = width * 0.6
    door_x = r.x1 + (width - door_w) / 2
    door_h = height * 0.84
    door_y = r.y2 - door_h
    arch_r = door_w / 2

    # Łukowate zwieńczenie, kamienna ościeżnica i okucia — bez tego prostokąt
    # z kreskami czytał się jak deska w ramie, a nie jak drzwi.
    jamb_w = door_w * 0.13
    jamb = (
        f'<path d="M {_r(door_x - jamb_w)} {_r(r.y2)} '
        f"L {_r(door_x - jamb_w)} {_r(door_y + arch_r)} "
        f"A {_r(arch_r + jamb_w)} {_r(arch_r + jamb_w)} 0 0 1 "
        f"{_r(door_x + door_w + jamb_w)} {_r(door_y + arch_r)} "
        f'L {_r(door_x + door_w + jamb_w)} {_r(r.y2)} Z" fill="#cdcdcd" stroke="#111" '
        f'stroke-width="{num(STROKE)}"/>'
    )

    leaf = (
        f'<path d="M {_r(door_x)} {_r(r.y2)} L {_r(door_x)} {_r(door_y + arch_r)} '
        f"A {_r(arch_r)} {_r(arch_r)} 0 0 1 {_r(door_x + door_w)} {_r(door_y + arch_r)} "
        f'L {_r(door_x + door_w)} {_r(r.y2)} Z" fill="#f7f7f7" stroke="#111" '
        f'stroke-width="{num(STROKE)}"/>'
    )

    planks = ""
    for i in (1, 2, 3):
        x = door_x + door_w * i / 4
        # Deski kończą się na łuku, więc górę przycinamy do jego wysokości.
        dx = abs(x - (door_x + arch_r))
        top = door_y + arch_r - math.sqrt(max(0, arch_r * arch_r - dx * dx))
        planks += _line(x, top, x, r.y2, 0.9)

    bands = "".join(
        _line(door_x, r.y2 - door_h * f, door_x + door_w, r.y2 - door_h * f, 1.6)
        for f in (0.42, 0.78)
    )

    handle = (
        f'<circle cx="{_r(door_x + door_w * 0.82)}" cy="{_r(r.y2 - door_h * 0.32)}" r="3.2" '
        'fill="#fff" stroke="#111" stroke-width="1.6"/>'
    )

    badge = (
        ""
        if lock is None or not show_lock
        else f'<circle cx="{_r(door_x + arch_r)}" cy="{_r(r.y2 - door_h * 0.6)}" r="10" '
        'fill="#111"/>'
        f'<text x="{_r(door_x + arch_r)}" y="{_r(r.y2 - door_h * 0.6 + 4.2)}" '
        'text-anchor="middle" font-size="13" font-weight="700" fill="#fff">'
        f"{lock}</text>"
    )

    return (
        f'<rect x="{_r(r.x1)}" y="{_r(r.y1)}" width="{_r(width)}" height="{_r(height)}" '
        'fill="#e8e8e8"/>'
        + jamb
        + leaf
        + planks
        + bands
        + handle
        + badge
        + _rect(r)
    )


def _clips() -> str:
    """
    Maski prześwitów. Geometria jest stała na każdej stronie, więc powtórzone
    `id` w kolejnych SVG-ach tego samego dokumentu nic nie psują — przeglądarka
    bierze pierwsze, a wszystkie są identyczne.
    """
    out = ""
    for side in ("left", "right"):
        pts = " ".join(f"{_r(x)},{_r(y)}" for x, y in _wall_quad(side))
        name = "zakret-l" if side == "left" else "zakret-p"
        out += f'<clipPath id="{name}"><polygon points="{pts}"/></clipPath>'
    return out


DEFS = f"""
<defs>
  {_clips()}
  <!--
    Ściany cieniowane we współrzędnych rysunku, a nie każdego wielokąta
    z osobna. Inaczej każdy kolejny odcinek korytarza dostawał pełny zakres
    gradientu i na styku odcinków pojawiał się widoczny szew.
  -->
  <linearGradient id="sciana-l" gradientUnits="userSpaceOnUse"
      x1="0" y1="0" x2="{num(VANISHING_X)}" y2="0">
    <stop offset="0" stop-color="#bcbcbc"/><stop offset="1" stop-color="#efefef"/>
  </linearGradient>
  <linearGradient id="sciana-p" gradientUnits="userSpaceOnUse"
      x1="{num(VIEW_WIDTH)}" y1="0" x2="{num(VANISHING_X)}" y2="0">
    <stop offset="0" stop-color="#bcbcbc"/><stop offset="1" stop-color="#efefef"/>
  </linearGradient>
  <!--
    Podłoga w układzie współrzędnych rysunku, a nie każdej figury z osobna.
    Dzięki temu posadzka widoczna w prześwicie zakrętu ma dokładnie ten sam ton,
    co posadzka pod nogami na tej samej wysokości — i czyta się jako jej ciąg
    dalszy, a nie jako osobna plama.
  -->
  <linearGradient id="podloga" gradientUnits="userSpaceOnUse"
      x1="0" y1="{num(VIEW_HEIGHT)}" x2="0" y2="{num(VANISHING_Y)}">
    <stop offset="0" stop-color="#d2d2d2"/><stop offset="1" stop-color="#f4f4f4"/>
  </linearGradient>
</defs>"""


# ------------------------------------------------------------------ #
# Schody na powierzchnię                                              #
# ------------------------------------------------------------------ #

STAIR_STEPS = 7
STAIR_FROM = 0.16
STAIR_TO = 0.74
#: Wysokość jednego stopnia w jednostkach rysunku, przed skróceniem perspektywą.
STAIR_RISE = 15


def _stairs() -> str:
    """
    Schody w górę, rysowane w perspektywie korytarza i na całą jego szerokość.

    Wcześniej były sylwetką widzianą z boku, wstawioną na środek kadru — czyli
    obrazkiem schodów, a nie schodami, na które gracz właśnie patrzy. Tutaj
    każdy stopień to podstopnica (pionowa ścianka) i stopnica (płaszczyzna
    pozioma) osadzone na tej samej głębi co reszta sceny, więc schody zwężają
    się i zbiegają razem z korytarzem.

    Rysujemy od najdalszego stopnia do najbliższego: bliższe mają zasłaniać
    dalsze, a nie odwrotnie.
    """

    def at(i: int):
        t = STAIR_FROM + (STAIR_TO - STAIR_FROM) * i / STAIR_STEPS
        base = FRAME.y2 + (VANISHING_Y - FRAME.y2) * t
        return (
            FRAME.x1 + (VANISHING_X - FRAME.x1) * t,
            FRAME.x2 + (VANISHING_X - FRAME.x2) * t,
            # Wzniesienie o `n` stopni widziane z głębokości t — im dalej, tym mniejsze.
            lambda n: base - STAIR_RISE * n * (1 - t),
        )

    parts: list[str] = []

    for i in range(STAIR_STEPS, 0, -1):
        here_x1, here_x2, here_level = at(i)
        ahead_x1, ahead_x2, ahead_level = at(i + 1)

        front = here_level(i)
        bottom = here_level(i - 1)

        # Stopnica: od krawędzi stopnia w głąb, aż do podstopnicy następnego.
        parts.append(
            _poly(
                [
                    (here_x1, front),
                    (here_x2, front),
                    (ahead_x2, ahead_level(i)),
                    (ahead_x1, ahead_level(i)),
                ],
                "#d9d9d9",
            )
        )

        # Podstopnica — to ona nadaje rytm i czyta się jako „stopień".
        parts.append(
            _poly(
                [
                    (here_x1, bottom),
                    (here_x2, bottom),
                    (here_x2, front),
                    (here_x1, front),
                ],
                "#f6f6f6",
            )
        )
        parts.append(_line(here_x1, front, here_x2, front))
        parts.append(_line(here_x1, bottom, here_x2, bottom, 0.9))

    # Wylot na powierzchnię: jasny, łukowaty otwór nad ostatnim stopniem.
    # Promienie rysowane kreską czytały się jak zadrapania na papierze, więc
    # światło pokazujemy samym prześwitem — biel na tle szarych stopni wystarcza.
    top_x1, top_x2, top_level = at(STAIR_STEPS + 1)
    top_y = top_level(STAIR_STEPS)
    width = (top_x2 - top_x1) * 0.86
    x1 = (top_x1 + top_x2) / 2 - width / 2
    arch_r = width / 2
    arch_top = max(FRAME.y1 + 8, top_y - arch_r - 16)

    arch = (
        f'<path d="M {_r(x1)} {_r(top_y)} L {_r(x1)} {_r(arch_top + arch_r)} '
        f"A {_r(arch_r)} {_r(arch_r)} 0 0 1 {_r(x1 + width)} {_r(arch_top + arch_r)} "
        f'L {_r(x1 + width)} {_r(top_y)} Z" fill="#ffffff" stroke="#111" '
        f'stroke-width="{num(STROKE)}"/>'
    )

    return arch + "".join(parts) + _line(top_x1, top_y, top_x2, top_y)


# ------------------------------------------------------------------ #
# Strzałki                                                            #
# ------------------------------------------------------------------ #


@dataclass(frozen=True, slots=True)
class SceneArrow:
    move: str  # 'forward' | 'left' | 'right'
    page: int
    lock: int | None = None


def _badge(cx: float, cy: float, page: int, lock: int | None = None) -> str:
    """Tabliczka z numerem strony — czarna, żeby czytała się i na jasnym, i na ciemnym."""
    digits = len(str(page))
    lock_width = 0 if lock is None else 18
    width = 16 + digits * 10 + lock_width
    height = 22

    text_x = cx if lock is None else cx - lock_width / 2
    lock_mark = (
        ""
        if lock is None
        else f'<circle cx="{_r(cx + width / 2 - 11)}" cy="{_r(cy)}" r="7.5" fill="#fff"/>'
        f'<text x="{_r(cx + width / 2 - 11)}" y="{_r(cy + 3.6)}" text-anchor="middle" '
        f'font-size="11" font-weight="700" fill="#111">{lock}</text>'
    )

    return (
        f'<rect x="{_r(cx - width / 2)}" y="{_r(cy - height / 2)}" width="{num(width)}" '
        f'height="{num(height)}" rx="5" fill="#111"/>'
        f'<text x="{_r(text_x)}" y="{_r(cy + 5.5)}" text-anchor="middle" font-size="15" '
        f'font-weight="700" fill="#fff">{page}</text>' + lock_mark
    )


def _forward_arrow(page: int, lock: int | None) -> str:
    """Strzałka „na wprost": trójkąt w dół, jak w pierwowzorze."""
    cx = VIEW_WIDTH / 2
    y = VIEW_HEIGHT - 34

    return (
        f'<path d="M {num(cx - 11)} {num(y - 12)} L {num(cx + 11)} {num(y - 12)} '
        f'L {num(cx)} {num(y + 2)} Z" fill="#111"/>' + _badge(cx, y + 20, page, lock)
    )


def _turn_arrow(side: str, page: int, lock: int | None = None) -> str:
    """
    Strzałka skrętu: łuk wychodzący z osi korytarza i zaginający się w bok,
    położony na posadzce bocznego przejścia. Prosta strzałka przy krawędzi kadru
    mówiła tylko „coś jest po lewej"; zagięta pokazuje sam ruch — że gracz się
    tu obraca i idzie w tamtą stronę.
    """
    direction = -1 if side == "left" else 1
    outer_x = FRAME.x1 if side == "left" else FRAME.x2
    far_x = FAR.x1 if side == "left" else FAR.x2

    mouth_x = (outer_x + far_x) / 2
    # Wysokość posadzki w połowie szerokości przejścia — strzałka leży na podłodze,
    # a nie na murze i nie na sylwetce potwora.
    base_y = (FRAME.y2 + FAR.y2) / 2
    bend_y = (FAR.y2 + base_y) / 2

    start_x = mouth_x - direction * 2
    start_y = bend_y + 28
    tip_x = mouth_x + direction * 26

    shaft = (
        f"M {_r(start_x)} {_r(start_y)} L {_r(start_x)} {_r(bend_y + 9)} "
        f"Q {_r(start_x)} {_r(bend_y)} {_r(start_x + direction * 10)} {_r(bend_y)} "
        f"L {_r(tip_x - direction * 10)} {_r(bend_y)}"
    )

    head = (
        f"M {_r(tip_x)} {_r(bend_y)} L {_r(tip_x - direction * 11)} {_r(bend_y - 8)} "
        f"L {_r(tip_x - direction * 11)} {_r(bend_y + 8)} Z"
    )

    # Biała obwódka pod spodem — strzałka bywa na styku posadzki i muru.
    return (
        f'<path d="{shaft}" fill="none" stroke="#fff" stroke-width="9" stroke-linecap="round" '
        'stroke-linejoin="round"/>'
        f'<path d="{head}" fill="#fff" stroke="#fff" stroke-width="6" stroke-linejoin="round"/>'
        f'<path d="{shaft}" fill="none" stroke="#111" stroke-width="4.5" stroke-linecap="round" '
        'stroke-linejoin="round"/>'
        f'<path d="{head}" fill="#111"/>'
        + _badge(mouth_x + direction * 8, start_y + 13, page, lock)
    )


#: Element sceny wstawiany zamiast sylwetki, gdy ma być częścią perspektywy.
SceneFeature = str  # 'stairs'


def corridor_svg(
    sight: Sight,
    arrows: list[SceneArrow] | None = None,
    sprite: str = "",
    feature: SceneFeature | None = None,
) -> str:
    arrows = arrows or []

    # Ściana znika tylko przy przejściu. Drzwi to nadal ściana — ze skrzydłem.
    gap = {"left": sight.left == "open", "right": sight.right == "open"}
    sides = ("left", "right")

    walls = "".join(
        _poly(_wall_quad(side), "url(#sciana-l)" if side == "left" else "url(#sciana-p)")
        for side in sides
        if not gap[side]
    )

    passages = "".join(
        _side_passage(
            side,
            "door" if sight.side(side) == "door" else "open",
            sight.locks.get(side),
        )
        for side in sides
        if sight.side(side) != "wall"
    )

    if sight.forward == "door":
        end = _end_door(FAR, sight.locks.get("forward"), sprite == "")
    elif sight.forward == "open":
        end = _end_opening(FAR)
    else:
        end = _end_wall(FAR)

    ink = "".join(_wall_edges(side) for side in sides if not gap[side])

    arrow_layer = "".join(
        _forward_arrow(arrow.page, arrow.lock)
        if arrow.move == "forward"
        else _turn_arrow(arrow.move, arrow.page, arrow.lock)
        for arrow in arrows
    )

    return "".join(
        [
            f'<svg viewBox="0 0 {num(VIEW_WIDTH)} {num(VIEW_HEIGHT)}" '
            'xmlns="http://www.w3.org/2000/svg" ',
            'preserveAspectRatio="xMidYMid meet" class="korytarz">',
            DEFS,
            f'<rect width="{num(VIEW_WIDTH)}" height="{num(VIEW_HEIGHT)}" fill="#fff"/>',
            _poly(FLOOR_QUAD, "url(#podloga)"),
            walls,
            passages,
            end,
            ink,
            _stairs() if feature == "stairs" else "",
            sprite,
            arrow_layer,
            "</svg>",
        ]
    )
