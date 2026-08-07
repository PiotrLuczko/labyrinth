"""
Testy warstwy druku. Wszystko tutaj dotyczy błędów, które ujawniają się
dopiero po wydrukowaniu i pocięciu kartek — czyli najdroższych.
"""

from __future__ import annotations

import math
import re

from labirynt.art.corridor import SceneArrow, corridor_svg
from labirynt.art.sprites import sprite_svg
from labirynt.book.book import ViewPage, build_book
from labirynt.book.views import Sight
from labirynt.content.bestiary import BESTIARY
from labirynt.pipeline.impose import quadrant_page_index
from labirynt.render.book import FRONT_MATTER_PAGES, render_book_html, total_sheets
from labirynt.util import polish_plural

from conftest import BASE


# --- imposycja 4-up ---------------------------------------------------- #


def test_cut_stack_po_pocieciu_strony_ida_po_kolei():
    for page_count in [4, 7, 12, 110, 115, 113]:
        sheets = math.ceil(page_count / 4)
        stacked: list[int] = []

        # Słupek spod ćwiartki q, arkusze po kolei — czyli to, co zostaje po cięciu.
        for quadrant in range(4):
            for sheet in range(sheets):
                index = quadrant_page_index("cut-stack", sheet, quadrant, sheets)
                if index < page_count:
                    stacked.append(index)

        assert stacked == list(range(page_count)), (
            f"{page_count} stron: po złożeniu słupków kolejność się nie zgadza"
        )


def test_zadna_strona_nie_trafia_na_dwie_cwiartki():
    for mode in ("cut-stack", "reading"):
        page_count = 115
        sheets = math.ceil(page_count / 4)
        seen: set[int] = set()

        for sheet in range(sheets):
            for quadrant in range(4):
                index = quadrant_page_index(mode, sheet, quadrant, sheets)
                if index >= page_count:
                    continue
                assert index not in seen, f"{mode}: strona {index} wydrukowana dwa razy"
                seen.add(index)

        assert len(seen) == page_count, f"{mode}: nie wszystkie strony trafiły na arkusze"


def test_kolejnosc_czytania_klade_pierwsze_cztery_na_pierwszym_arkuszu():
    sheets = math.ceil(115 / 4)
    for quadrant in range(4):
        assert quadrant_page_index("reading", 0, quadrant, sheets) == quadrant


# --- rysunek korytarza ------------------------------------------------- #


def sight(**over) -> Sight:
    values = {"forward": "open", "left": "wall", "right": "wall", "locks": {}}
    values.update(over)
    return Sight(**values)


def test_zawsze_produkuje_domkniety_svg():
    for forward in ("open", "wall", "door"):
        for left in ("open", "wall", "door"):
            for right in ("open", "wall", "door"):
                arrows = [SceneArrow(move="forward", page=12, lock=1)]
                if left != "wall":
                    arrows.append(SceneArrow(move="left", page=7))
                if right != "wall":
                    arrows.append(SceneArrow(move="right", page=103))

                svg = corridor_svg(
                    sight(forward=forward, left=left, right=right, locks={"forward": 1}),
                    arrows,
                )

                label = f"{forward}/{left}/{right}"
                assert svg.startswith("<svg "), f"{label}: brak nagłówka"
                assert svg.endswith("</svg>"), f"{label}: SVG niedomknięty"
                assert "NaN" not in svg, f"{label}: NaN we współrzędnych"
                assert "None" not in svg, f"{label}: dziura w danych"


def test_nie_rysuje_sufitu():
    svg = corridor_svg(sight())
    assert 'id="sufit"' not in svg, "wróciła płaszczyzna sufitu"


def test_strzalka_skretu_tylko_tam_gdzie_jest_otwor():
    svg = corridor_svg(
        sight(left="open"),
        [SceneArrow(move="left", page=44), SceneArrow(move="forward", page=88)],
    )

    # Zagięty trzon rysujemy krzywą Béziera — po prostej strzałce nie byłoby widać skrętu.
    assert " Q " in svg, "strzałka skrętu nie jest zagięta"
    assert ">44<" in svg
    assert ">88<" in svg


def test_przejscie_w_bok_zabiera_cala_sciane():
    # Front jako mur, żeby do porównania nie wchodził tunel na wprost —
    # on też cieniuje ściany.
    solid = corridor_svg(sight(forward="wall"))
    open_side = corridor_svg(sight(forward="wall", right="open"))

    def walls_right(svg: str) -> int:
        return len(re.findall(r"url\(#sciana-p\)", svg))

    assert walls_right(solid) == 1, "pełna prawa ściana to dokładnie jeden wielokąt"
    assert walls_right(open_side) == 0, (
        "przy przejściu znika cała ściana — połowiczny otwór zostawiał wiszący kawałek muru"
    )


def test_przez_zakret_widac_mur_i_posadzke():
    open_side = corridor_svg(sight(forward="wall", left="open"))

    assert 'clip-path="url(#zakret-l)"' in open_side, "zawartość zakrętu nie jest przycięta"
    assert "url(#podloga)" in open_side, "brak posadzki w prześwicie"
    assert 'fill="#f0f0f0"' in open_side, "brak muru w tle zakrętu"


def test_drzwi_w_boku_zostawiaja_sciane():
    door = corridor_svg(sight(forward="wall", left="door", locks={"left": 2}))

    assert "url(#sciana-l)" in door, "drzwi to nadal ściana — ze skrzydłem"
    assert ">2<" in door, "brak numeru zamka na bocznych drzwiach"


def test_schody_rysuje_sama_scena():
    flat = corridor_svg(sight(), [])
    with_stairs = corridor_svg(sight(), [], "", "stairs")

    assert len(with_stairs) > len(flat), "schody nic nie dorysowały"
    assert "NaN" not in with_stairs


def test_numer_zamka_znika_gdy_zaslonilaby_go_sylwetka():
    door_sight = sight(forward="door", locks={"forward": 3})

    bez = corridor_svg(door_sight, [])
    ze = corridor_svg(door_sight, [], sprite_svg("szkielet"))

    assert ">3<" in bez, "bez sylwetki numer zamka powinien być widoczny"
    assert ">3<" not in ze, "z sylwetką numer zamka zostałby zasłonięty"


def test_kazdy_potwor_ma_sylwetke():
    for monster in BESTIARY:
        assert sprite_svg(monster.sprite) != "", f"{monster.name}: brak rysunku"


# --- dokument HTML ----------------------------------------------------- #

BOOK = build_book(BASE)
HTML = render_book_html(BOOK)


def test_zawiera_materialy_wstepne_i_wszystkie_strony():
    count = len(re.findall(r'class="strona', HTML))
    assert count == total_sheets(BOOK)
    assert total_sheets(BOOK) == FRONT_MATTER_PAGES + len(BOOK.pages)


def test_strony_ida_w_dokumencie_wedlug_numerow():
    # Strony zwycięstwa i śmierci też noszą numer, tylko inaczej wypozycjonowany.
    numbers = [
        int(m) for m in re.findall(r'<div class="numer"[^>]*>(\d+)</div>', HTML)
    ]

    assert numbers == list(range(1, len(BOOK.pages) + 1)), (
        "kolejność kartek nie zgadza się z numeracją — odsyłacze trafią w złe strony"
    )


def test_nie_zostawia_nieprzetworzonych_wstawek():
    assert "undefined" not in HTML, "w dokumencie wylądowało undefined"
    assert "NaN" not in HTML, "w dokumencie wylądowało NaN"
    assert "None" not in HTML, "w dokumencie wylądował surowy None"
    assert "object at 0x" not in HTML, "w dokumencie wylądował surowy obiekt"


def test_kazda_strona_z_potworem_niesie_pasek_k6():
    monster_pages = sum(
        1 for p in BOOK.pages if isinstance(p, ViewPage) and p.content.type == "monster"
    )
    strips = len(re.findall(r'class="pasek"', HTML))
    assert strips == monster_pages


def test_podaje_numer_strony_smierci_wszedzie_gdzie_mozna_zginac():
    assert f"idź na stronę <strong>{BOOK.death_page}</strong>" in HTML, (
        "brak odsyłacza do strony śmierci przy walce"
    )


# --- polszczyzna ------------------------------------------------------- #


def test_liczebnik_odmienia_rzeczownik():
    forms = ("moneta", "monety", "monet")
    assert polish_plural(1, *forms) == "moneta"
    assert [polish_plural(n, *forms) for n in (2, 3, 4)] == ["monety"] * 3
    assert [polish_plural(n, *forms) for n in (0, 5, 6, 9, 11)] == ["monet"] * 5
    # Nastolatki są wyjątkiem od reguły końcówek: „13 monet", nie „13 monety".
    assert [polish_plural(n, *forms) for n in (12, 13, 14)] == ["monet"] * 3
    assert [polish_plural(n, *forms) for n in (22, 23, 24, 152)] == ["monety"] * 4


def test_sakiewka_zgadza_rzeczownik_z_liczba():
    """Sakiewka losuje 2..6 monet, więc obie formy trafiają na wydrukowane strony."""
    seen = set()
    for page in BOOK.pages:
        if not isinstance(page, ViewPage):
            continue
        item = page.content.item
        if page.content.type != "item" or item is None or item.kind != "coins":
            continue

        expected = polish_plural(item.amount, "monetę", "monety", "monet")
        assert f"<strong>{item.amount}</strong> {expected}." in HTML, (
            f"strona {page.page}: brak odmiany {item.amount} {expected} w dokumencie"
        )
        seen.add(expected)

    assert seen, "w tym egzemplarzu nie ma ani jednej sakiewki — test nic nie sprawdza"
