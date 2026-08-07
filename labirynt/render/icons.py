"""
Drobne ikony wstawiane bezpośrednio w HTML.

Wszystko rysowane jako SVG, a nie znaki Unicode: font w przeglądarce
drukującej może nie mieć danego glifu i zamiast serca wyjdzie prostokąt,
czego nie widać aż do wydruku.
"""

from __future__ import annotations


def heart(klasa: str = "serce") -> str:
    return (
        f'<svg class="{klasa}" viewBox="0 0 24 24" fill="none" stroke="#111" '
        'stroke-width="2.2">'
        '<path d="M12 21C12 21 3 14.5 3 8.8A4.8 4.8 0 0 1 12 6a4.8 4.8 0 0 1 9 2.8C21 14.5 12 21 12 21z"/>'
        "</svg>"
    )


_PIPS: dict[int, list[tuple[int, int]]] = {
    1: [(12, 12)],
    2: [(7, 7), (17, 17)],
    3: [(7, 7), (12, 12), (17, 17)],
    4: [(7, 7), (17, 7), (7, 17), (17, 17)],
    5: [(7, 7), (17, 7), (12, 12), (7, 17), (17, 17)],
    6: [(7, 6), (17, 6), (7, 12), (17, 12), (7, 18), (17, 18)],
}


def die(face: int, klasa: str = "kostka") -> str:
    """Oczko kostki jako rysunek — także losownik w rogu strony."""
    pips = "".join(
        f'<circle cx="{x}" cy="{y}" r="2.1" fill="#111"/>' for x, y in _PIPS.get(face, [])
    )

    return (
        f'<svg class="{klasa}" viewBox="0 0 24 24">'
        '<rect x="1.4" y="1.4" width="21.2" height="21.2" rx="4" fill="#fff" '
        'stroke="#111" stroke-width="1.8"/>'
        f"{pips}</svg>"
    )


ARROW_FORWARD = (
    '<svg viewBox="0 0 24 24" width="10" height="10" fill="#fff"><path d="M12 21 3 7h18z"/></svg>'
)
ARROW_LEFT = (
    '<svg viewBox="0 0 24 24" width="10" height="10" fill="#fff"><path d="M3 12 17 3v18z"/></svg>'
)
ARROW_RIGHT = (
    '<svg viewBox="0 0 24 24" width="10" height="10" fill="#fff"><path d="M21 12 7 21V3z"/></svg>'
)
#: Zawróć — biała, bo leży na czarnej tabliczce celu, jak strzałki skrętu.
ARROW_BACK = (
    '<svg viewBox="0 0 24 24" width="12" height="12" fill="none" stroke="#fff" '
    'stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M9 5 3 11l6 6"/><path d="M3 11h11a6 6 0 0 1 0 12h-3"/></svg>'
)

#: Moneta. Pełny krążek z białym pierścieniem — przy 3 mm na wydruku sam kontur
#: gubi wnętrze i symbol czyta się raz jak „$", raz jak „(i)". Wypełniona plama
#: z jasnym oczkiem trzyma się w każdej skali i jest ta sama w zasadach,
#: u handlarza i w stopce.
COIN = (
    '<svg viewBox="0 0 24 24" width="11" height="11">'
    '<circle cx="12" cy="12" r="9.5" fill="#111"/>'
    '<circle cx="12" cy="12" r="4.6" fill="none" stroke="#fff" stroke-width="2.2"/></svg>'
)
