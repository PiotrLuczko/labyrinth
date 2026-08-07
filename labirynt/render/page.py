"""
Renderowanie pojedynczej strony gry do HTML.

Układ odwzorowuje oryginalny notes: obrazek z numerami stron na strzałkach,
pod nim tekst wydarzenia, mechanika, checkbox stanu, a na dole zawróć /
liczniki / numer strony.
"""

from __future__ import annotations

from typing import Sequence

from ..art.corridor import SceneArrow, corridor_svg
from ..art.sprites import sprite_svg
from ..book.book import PageExit, ViewPage
from ..book.simulate import FLEE_COST
from ..content.types import (
    CellContent,
    CombatStrip,
    checkbox_label,
    needs_checkbox,
    offer_description,
    offer_name,
)
from ..util import polish_plural
from .icons import ARROW_BACK, COIN, die, heart


def _escape(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _sprite_for(content: CellContent) -> str:
    """Sylwetka pasująca do zawartości pola — albo nic, gdy w pokoju naprawdę nic nie ma."""
    # Pusty pokój bywa pusty tylko z nazwy: jeśli tekst wspomina o bucie
    # czy zaciekach, ten rekwizyt musi być widoczny na rysunku.
    if content.type == "empty":
        return sprite_svg(content.sprite, content.placement or "floor") if content.sprite else ""
    if content.type == "monster":
        assert content.monster is not None
        return sprite_svg(content.monster.sprite)
    if content.type == "trap":
        return sprite_svg("pulapka")
    if content.type == "shrine":
        return sprite_svg("oltarz")
    if content.type == "merchant":
        return sprite_svg("handlarz")
    # Schody rysuje sam korytarz (patrz SceneFeature) — mają być w perspektywie
    # i na całą jego szerokość, a sylwetka zawsze byłaby obrazkiem na środku.
    if content.type == "exit":
        return ""
    if content.type == "item":
        assert content.item is not None
        kind = content.item.kind
        return sprite_svg(
            "klucz"
            if kind == "key"
            else "mikstura"
            if kind == "potion"
            else "monety"
            if kind == "coins"
            else "ekwipunek"
        )
    return ""


def _scene_arrows(exits: Sequence[PageExit]) -> list[SceneArrow]:
    """
    Strzałki są częścią rysunku, a nie nakładką nad nim.

    Wcześniej leżały jako elementy HTML przy krawędziach obrazka i mówiły tylko
    „coś jest po lewej". Rysowane wewnątrz SVG siadają dokładnie przy otworze,
    który opisują, i mogą się zaginać — dzięki temu widać, że gracz *skręca*,
    a nie że idzie prosto w bok kadru.
    """
    return [
        SceneArrow(move=e.move, page=e.page, lock=e.lock) for e in exits if e.move != "back"
    ]


def _strip_html(strip: CombatStrip) -> str:
    """Pasek walki: sześć pól, po jednym na oczko kostki."""
    cells = ""
    for index, outcome in enumerate(strip):
        face = die(index + 1)
        if outcome.kind == "damage":
            cells += f'<div class="pole pole--rana">{face}<span>−{outcome.hp} HP</span></div>'
        elif outcome.kind == "miss":
            cells += f'<div class="pole pole--pudlo">{face}<span>PUDŁO</span></div>'
        else:
            label = f"TRAF ×{outcome.hearts}" if outcome.hearts > 1 else "TRAFIENIE"
            cells += f'<div class="pole">{face}<span>{label}</span></div>'

    return f'<div class="pasek">{cells}</div>'


def _content_html(content: CellContent, death_page: int) -> str:
    if content.type == "start":
        return (
            '<div class="naglowek">WEJŚCIE DO LOCHU</div>'
            '<div class="opis">Za tobą zapadła się ziemia. Przed tobą korytarz. '
            "Zaznacz to pole na mapie i ruszaj.</div>"
        )

    if content.type == "exit":
        return (
            '<div class="naglowek">ŚWIATŁO DNIA</div>'
            '<div class="opis">Schody w górę, a na nich powietrze, które nie śmierdzi. '
            "Udało ci się.</div>"
        )

    if content.type == "empty":
        return f'<div class="opis"><em>{_escape(content.flavor)}</em></div>'

    if content.type == "trap":
        return (
            f'<div class="naglowek">{_escape(content.name)}</div>'
            f'<div class="opis">{_escape(content.flavor)} '
            f"<strong>Tracisz {content.damage} HP.</strong></div>"
        )

    if content.type == "shrine":
        return (
            '<div class="naglowek">OŁTARZ</div>'
            f'<div class="opis">{_escape(content.flavor)} '
            "<strong>Uzupełnij HP do pełna.</strong></div>"
        )

    if content.type == "item":
        item = content.item
        assert item is not None
        if item.kind == "key":
            effect = f"Otwiera drzwi z numerem <strong>{item.lock}</strong>."
            title = "KLUCZ"
        elif item.kind == "potion":
            effect = f"Wypij, kiedy zechcesz: <strong>+{item.heal} HP</strong>."
            title = "MIKSTURA"
        elif item.kind == "coins":
            monety = polish_plural(item.amount, "monetę", "monety", "monet")
            effect = f"Zyskujesz <strong>{item.amount}</strong> {monety}."
            title = "SAKIEWKA"
        else:
            effect = f"<strong>{_escape(item.effect)}</strong>"
            title = _escape(item.name)

        return (
            f'<div class="naglowek">{title}</div>'
            f'<div class="opis">{_escape(content.flavor)} {effect}</div>'
        )

    if content.type == "merchant":
        rows = "".join(
            '<div class="pozycja"><span class="kratka"></span>'
            f"<span><strong>{_escape(offer_name(offer))}</strong> — "
            f"{_escape(offer_description(offer))}</span>"
            f'<span class="cena">{offer.price} {COIN}</span></div>'
            for offer in content.offers
        )

        return (
            '<div class="naglowek">HANDLARZ</div>'
            f'<div class="opis">{_escape(content.flavor)}</div>'
            f'<div class="oferta">{rows}</div>'
        )

    if content.type == "monster":
        monster = content.monster
        assert monster is not None
        hearts = heart() * monster.hearts

        return (
            f'<div class="naglowek">{_escape(monster.name)}</div>'
            f'<div class="opis">{_escape(monster.flavor)}</div>'
            f'<div class="serca"><span>Serca:</span>{hearts}</div>'
            + _strip_html(monster.strip)
            + '<div class="opis nota">'
            "Rzucaj, aż odhaczysz wszystkie serca. Ucieczka: "
            f"<strong>−{FLEE_COST} HP</strong> i zawróć — odhaczone serca zostają. "
            f"Przy 0 HP idź na stronę <strong>{death_page}</strong>.</div>"
        )

    return ""


def _checkbox_html(content: CellContent) -> str:
    if not needs_checkbox(content):
        return ""
    label = checkbox_label(content)
    if not label:
        return ""
    return (
        f'<div class="odhacz"><span class="kratka"></span><span>{_escape(label)}</span></div>'
    )


def _footer_html(page: ViewPage) -> str:
    """
    Stopka: numer powrotu, kratki na zmianę stanu i numer strony.

    Kratki są opisane znakami „+" i „−", bo to miejsce na *zmianę* zdobytą na tej
    stronie, a nie na cały zapas. Bez tych znaków dwie puste ramki czytały się
    jak dwa punkty życia i gracz pytał, czemu ma go tak mało.
    """
    back = next((e for e in page.exits if e.move == "back"), None)

    def counter(label: str) -> str:
        return (
            f'<div class="licznik"><span class="etykieta">{label}</span>'
            '<span class="para"><b>+</b><span></span><b>−</b><span></span></span></div>'
        )

    return (
        '<div class="stopka">'
        f'<div class="zawroc">{ARROW_BACK}<span>{back.page if back else "—"}</span></div>'
        '<div class="liczniki">'
        + counter("HP")
        + counter(COIN)
        + "</div>"
        + f'<div class="numer">{page.page}</div>'
        + "</div>"
    )


def render_view_page(page: ViewPage, death_page: int) -> str:
    svg = corridor_svg(
        page.sight,
        _scene_arrows(page.exits),
        _sprite_for(page.content),
        "stairs" if page.content.type == "exit" else None,
    )

    return (
        '<section class="strona">'
        f'<div class="scena">{svg}</div>'
        # Po scenie, nie przed: obrazek ma własne białe tło i przy druku zakrywał
        # losownik w całości, choć w przeglądarce jeszcze się przebijał.
        + die(page.die, "losownik")
        + f'<div class="tresc">{_content_html(page.content, death_page)}'
        f'{_checkbox_html(page.content)}</div>'
        + _footer_html(page)
        + "</section>"
    )
