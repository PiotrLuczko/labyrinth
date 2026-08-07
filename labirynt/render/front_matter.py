"""
Strony nienumerowane: okładka, zasady, karta postaci i siatka do rysowania
mapy. Idą przed grą, żeby pula numerów 1..N należała wyłącznie do labiryntu.

Zasady muszą zmieścić się na dwóch stronach A6 — jeśli przestaną, to znak,
że mechanika urosła ponad to, co da się grać z notesem w jednej ręce.
"""

from __future__ import annotations

from ..book.book import Book
from ..book.simulate import FLEE_COST
from ..content.flavor import PRICES
from ..content.types import SCORE_FORMULA
from ..util import polish_plural
from .icons import COIN, die, heart


def _page(extra_class: str, inner: str) -> str:
    return f'<section class="strona strona--tekst {extra_class}">{inner}</section>'


def _cover(book: Book) -> str:
    return _page(
        "strona--srodek",
        "<h1>LABIRYNT</h1>"
        '<p style="font-size:3.2mm">Gra dla jednej osoby, jednej kostki k6 i długopisu.</p>'
        f'<div style="margin:6mm 0">{die(6, "kostka")}</div>'
        "<p><strong>Zaczynasz na stronie 1.</strong></p>"
        f'<p style="font-size:2.4mm;color:#555">egzemplarz {book.config.seed} · '
        f"{len(book.pages)} {polish_plural(len(book.pages), 'strona', 'strony', 'stron')} "
        "gry</p>",
    )


def _rules_one() -> str:
    return _page(
        "",
        "<h1>Zasady</h1>"
        "<h2>Ruch</h2>"
        "<p>Każda strona to jedno miejsce w labiryncie, widziane w jedną stronę. "
        "Strzałki na obrazku pokazują, dokąd możesz pójść i na którą stronę przejść. "
        "Strzałka w bok oznacza skręt <em>i</em> krok naraz.</p>"
        "<p>W lewym dolnym rogu każdej strony jest numer powrotu — zawracasz w miejscu, "
        "nie zmieniając pola.</p>"
        "<h2>Co jest na stronie</h2>"
        "<ul>"
        f'<li>{die(4, "kostka")} <strong>w ramce w prawym górnym rogu</strong> — zapasowy '
        "losownik, gdy nie masz kostki (patrz dalej),</li>"
        # Ten sam znaczek co w stopce karty, nie znak „¢" z klawiatury — inaczej
        # legenda opisuje coś, czego gracz na stronie nie znajdzie.
        f"<li><strong>HP + −</strong> i <strong>{COIN} + −</strong> na dole — kratki na to, ile "
        "<em>zyskujesz lub tracisz na tej stronie</em>. Zapas liczysz na karcie postaci,</li>"
        '<li><strong>czarna tabliczka z numerem</strong> — zawsze znaczy „idź na tę stronę". '
        "Tak samo przy strzałkach na obrazku, jak przy zawracaniu w lewym dolnym rogu,</li>"
        "<li><strong>duża liczba w prawym dolnym rogu</strong> — numer <em>tej</em> strony, "
        "czyli miejsce, w którym stoisz.</li>"
        "</ul>"
        "<h2>Mapa</h2>"
        "<p>Rysuj ją sam na siatce z tyłu. Bez mapy zgubisz się po dziesięciu stronach.</p>"
        "<h2>Drzwi</h2>"
        "<p>Drzwi z numerem otwiera klucz z tym samym numerem.</p>",
    )


def _rules_two(book: Book) -> str:
    return _page(
        "",
        "<h1>Walka</h1>"
        f"<p>Potwór ma serca {heart()} wydrukowane na stronie. Rzuć k6 i odczytaj wynik "
        "z paska pod obrazkiem:</p>"
        "<ul>"
        "<li><strong>−X HP</strong> — tracisz tyle życia,</li>"
        "<li><strong>PUDŁO</strong> — nic się nie dzieje,</li>"
        "<li><strong>TRAFIENIE</strong> — skreśl serce potwora.</li>"
        "</ul>"
        "<p>Rzucaj, aż skreślisz wszystkie serca. Skreślone serca "
        "<strong>zostają skreślone</strong> "
        f"— możesz uciec (koszt <strong>{FLEE_COST} HP</strong>, zawracasz) "
        "i wrócić później.</p>"
        "<p>Dopóki potwór żyje, jedyne wyjście ze strony to zawrócenie.</p>"
        f"<p>Gdy HP spadnie do zera, idź na stronę <strong>{book.death_page}</strong>.</p>"
        "<h2>Bez kostki?</h2>"
        "<p>W prawym górnym rogu każdej strony, w kwadratowej ramce, jest oczko "
        f'{die(2, "kostka")}. '
        "Zamiast rzutu przekartkuj książeczkę na chybił trafił i odczytaj oczko ze strony, "
        "na której palec się zatrzymał. Oczka są rozdane po równo, więc losowanie "
        "jest uczciwe.</p>"
        f"<h2>Monety {COIN}</h2>"
        f'<p>Wydajesz je u handlarzy: mikstura {PRICES["potion"]}&nbsp;{COIN}, '
        f'opatrunek {PRICES["heal"]}&nbsp;{COIN}, ekwipunek {PRICES["gear"]}&nbsp;{COIN}. '
        "Te, które zostaną, liczą się do wyniku.</p>",
    )


def _character_sheet(book: Book) -> str:
    start_hp = book.config.player.start_hp
    max_hp = book.config.player.max_hp
    # Amulet podnosi limit o 3, więc tor musi mieć zapas ponad startowy limit.
    hp_boxes = "<span></span>" * (max_hp + 3)
    coin_boxes = "<span></span>" * 24
    key_boxes = "".join(
        f'<span style="position:relative"><b style="position:absolute;inset:0;\n'
        f"      display:flex;align-items:center;justify-content:center;"
        f'font-size:3mm">{lock.id}</b></span>'
        for lock in book.plan.locks
    )

    return _page(
        "",
        "<h1>Karta postaci</h1>"
        f"<h2>Życie — start {start_hp}, limit {max_hp}</h2>"
        f'<div class="tor">{hp_boxes}</div>'
        f'<h2>Monety</h2><div class="tor">{coin_boxes}</div>'
        f'<h2>Klucze</h2><div class="tor">{key_boxes}</div>'
        "<h2>Ekwipunek i mikstury</h2>"
        '<div style="border:0.4mm solid #111;border-radius:1mm;height:26mm;'
        'margin-top:1mm"></div>'
        f'<p style="font-size:2.4mm;color:#555">Wynik końcowy: {SCORE_FORMULA}.</p>',
    )


def _map_sheet(book: Book) -> str:
    width = book.config.maze.width
    height = book.config.maze.height
    cells = "<div></div>" * (width * height)

    return _page(
        "",
        "<h1>Mapa</h1>"
        '<p style="font-size:2.6mm">Zaznaczaj pola, przejścia, drzwi i to, co już zabrałeś. '
        "Labirynt mieści się w tej siatce.</p>"
        f'<div class="kratkownica" style="grid-template-columns:repeat({width},1fr)">'
        f"{cells}</div>"
        '<p style="font-size:2.4mm;color:#555">Nie musisz zaczynać od rogu — zacznij gdzieś '
        "w środku, bo nie wiesz jeszcze, w którą stronę pójdzie labirynt.</p>",
    )


def render_front_matter(book: Book) -> str:
    return "".join(
        [
            _cover(book),
            _rules_one(),
            _rules_two(book),
            _character_sheet(book),
            _map_sheet(book),
        ]
    )


def render_victory_page(book: Book) -> str:
    return _page(
        "strona--srodek",
        "<h1>WOLNOŚĆ</h1>"
        "<p>Wychodzisz na powierzchnię. Labirynt zostaje za tobą i — o ile ktoś cię pyta — "
        "nigdy tam nie byłeś.</p>"
        f'<p style="margin-top:4mm"><strong>Wynik: {SCORE_FORMULA}</strong></p>'
        '<div style="border:0.5mm solid #111;border-radius:1mm;width:34mm;height:14mm;'
        'margin:3mm auto"></div>'
        '<p style="font-size:2.5mm;color:#555">Spróbuj jeszcze raz i pobij własny wynik — '
        "labirynt jest ten sam, ale trasa nie musi być.</p>"
        f'<div class="numer" style="margin:4mm auto 0">{book.victory_page}</div>',
    )


def render_death_page(book: Book) -> str:
    return _page(
        "strona--srodek",
        "<h1>KONIEC</h1>"
        "<p>Osuwasz się po ścianie. Ktoś kiedyś znajdzie twoje buty i uzna, "
        "że są w jego rozmiarze.</p>"
        '<p style="margin-top:4mm">Weź czystą kartę postaci, wymaż mapę i wróć na '
        "<strong>stronę 1</strong>. Tym razem już wiesz, gdzie stoi ten pierwszy szkielet.</p>"
        f'<div class="numer" style="margin:5mm auto 0">{book.death_page}</div>',
    )
