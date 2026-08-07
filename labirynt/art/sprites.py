"""
Sylwetki potworów i przedmiotów wstawiane w środek korytarza.

To są *placeholdery* — proste figury, żeby cały łańcuch do PDF-a działał
i żeby dało się ocenić kompozycję strony. Docelowo każdą z nich podmienia się
na rysunek: wystarczy położyć plik `labirynt/art/sprites/<id>.svg` i zostanie
użyty zamiast figury z kodu. Plik ma być narysowany w układzie 100×100
z pozycją (0,0) w lewym górnym rogu — resztą zajmuje się osadzanie.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from ..util import fixed, js_round, num
from .corridor import VIEW_HEIGHT, VIEW_WIDTH

SPRITE_DIR = Path(__file__).resolve().parent / "sprites"


@dataclass(frozen=True, slots=True)
class Box:
    x: float
    y: float
    size: float
    shadow: bool


#: Gdzie i jak duży ląduje rysunek.
#:
#: `creature` — stopy poniżej dalekiej ściany, czyli na podłodze kilka kroków
#:   przed graczem; inaczej figura wyglądałaby jak obrazek powieszony na końcu
#:   korytarza.
#: `floor` — drobiazg pod nogami, wyraźnie mniejszy: but czy wiadro nie mogą
#:   dominować sceny tak jak potwór.
#: `wall` — na ścianie w głębi, na wysokości wzroku.
BOXES: dict[str, Box] = {
    # Węższa i niżej niż dawniej: przy 94 jednostkach sylwetka była szersza od
    # dalekiej ściany i zasłaniała ją w całości. Gracz nie widział wtedy
    # najważniejszej rzeczy — czy za potworem jest mur, czy korytarz idzie dalej.
    "creature": Box(VIEW_WIDTH / 2 - 38, VIEW_HEIGHT * 0.76 - 76, 76, True),
    # Wyżej niż wynikałoby z perspektywy — niżej rekwizyt wchodził na strzałkę
    # „na wprost", a numer strony musi zostać czytelny.
    "floor": Box(VIEW_WIDTH / 2 - 27, VIEW_HEIGHT * 0.72 - 54, 54, True),
    "wall": Box(VIEW_WIDTH / 2 - 28, VIEW_HEIGHT * 0.4 - 28, 56, False),
}

S = 'stroke="#111" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"'
FILL_LIGHT = 'fill="#fff"'
FILL_DARK = 'fill="#2b2b2b"'


def _bat(cx: float, cy: float, scale: float) -> str:
    """
    Sylwetka nietoperza w locie. Chmara to trzy takie same kształty w różnych
    rozmiarach — powtórzenie czyta się jako stado, a pojedynczy kształt jako
    plamka, co było wadą poprzedniej wersji.
    """
    w = 40 * scale
    h = 20 * scale

    def n(v: float) -> str:
        return num(js_round(v * 10) / 10)

    def wing(direction: int) -> str:
        return (
            f'<path d="M {n(cx)} {n(cy)} L {n(cx + direction * w)} {n(cy - h)} '
            f"Q {n(cx + direction * w * 0.72)} {n(cy + h * 0.12)} "
            f"{n(cx + direction * w * 0.56)} {n(cy + h * 0.42)} "
            f"Q {n(cx + direction * w * 0.44)} {n(cy + h * 0.1)} "
            f"{n(cx + direction * w * 0.27)} {n(cy + h * 0.32)} "
            f'Q {n(cx + direction * w * 0.15)} {n(cy + h * 0.02)} {n(cx)} {n(cy)} Z" '
            f"{FILL_LIGHT} {S}/>"
        )

    return (
        wing(-1)
        + wing(1)
        + f'<ellipse cx="{n(cx)}" cy="{n(cy + h * 0.1)}" rx="{n(w * 0.16)}" '
        f'ry="{n(h * 0.5)}" {FILL_LIGHT} {S}/>'
        + f'<path d="M {n(cx - w * 0.13)} {n(cy - h * 0.4)} L {n(cx - w * 0.2)} '
        f'{n(cy - h * 0.85)} L {n(cx - w * 0.02)} {n(cy - h * 0.55)} Z" {FILL_LIGHT} {S}/>'
        + f'<path d="M {n(cx + w * 0.13)} {n(cy - h * 0.4)} L {n(cx + w * 0.2)} '
        f'{n(cy - h * 0.85)} L {n(cx + w * 0.02)} {n(cy - h * 0.55)} Z" {FILL_LIGHT} {S}/>'
        + f'<circle cx="{n(cx - w * 0.06)}" cy="{n(cy)}" r="{n(w * 0.045)}" {FILL_DARK}/>'
        + f'<circle cx="{n(cx + w * 0.06)}" cy="{n(cy)}" r="{n(w * 0.045)}" {FILL_DARK}/>'
    )


#: Placeholdery w układzie 100×100. Celowo proste: mają się czytać jako
#: sylwetka przy wysokości 2 cm na wydruku, nie udawać ilustracji.
PLACEHOLDERS: dict[str, str] = {
    "szczur": f"""<path d="M16 84 Q4 60 22 48 Q44 36 64 46 Q78 53 82 68 Q84 82 72 86 Z" {FILL_LIGHT} {S}/>
    <path d="M72 86 Q94 82 98 68 Q100 58 90 55 L82 68 Z" {FILL_LIGHT} {S}/>
    <circle cx="64" cy="40" r="11" {FILL_LIGHT} {S}/>
    <circle cx="78" cy="64" r="3.6" {FILL_DARK}/>
    <path d="M16 84 Q2 90 8 97 Q15 102 26 96" fill="none" {S}/>
    <path d="M34 86 L32 97 M56 86 L58 97" fill="none" {S}/>
    <path d="M93 74 L97 80" fill="none" {S}/>
    <path d="M94 60 L100 56 M95 68 L100 70" fill="none" stroke="#111" stroke-width="2.2"/>""",
    "nietoperze": f"{_bat(50, 34, 1)}{_bat(20, 66, 0.62)}{_bat(78, 70, 0.55)}",
    "sluz": f"""<path d="M8 88 Q4 62 18 50 Q30 40 30 28 Q40 40 50 32 Q58 42 68 30
             Q70 44 82 50 Q96 60 92 88 Z" {FILL_LIGHT} {S}/>
    <path d="M22 88 Q26 98 34 88 M52 88 Q56 100 64 88 M74 88 Q78 96 84 88" fill="none" {S}/>
    <circle cx="38" cy="62" r="7" {FILL_DARK}/>
    <circle cx="64" cy="62" r="7" {FILL_DARK}/>
    <path d="M44 76 Q51 82 58 76" fill="none" {S}/>
    <path d="M20 66 L14 70" fill="none" stroke="#111" stroke-width="2.2"/>""",
    "goblin": f"""<path d="M32 32 Q32 12 50 12 Q68 12 68 32 Q68 46 50 48 Q32 46 32 32 Z" {FILL_LIGHT} {S}/>
    <path d="M33 28 L10 12 L31 38 Z" {FILL_LIGHT} {S}/>
    <path d="M67 28 L90 12 L69 38 Z" {FILL_LIGHT} {S}/>
    <circle cx="43" cy="26" r="3.2" {FILL_DARK}/><circle cx="58" cy="26" r="3.2" {FILL_DARK}/>
    <path d="M50 24 Q56 30 50 36" fill="none" {S}/>
    <path d="M38 40 Q50 48 62 40 Z" {FILL_LIGHT} {S}/>
    <path d="M42 41 L44 45 M50 42 L50 46 M58 41 L56 45" fill="none"
      stroke="#111" stroke-width="2.4"/>
    <path d="M38 54 Q50 48 62 54 L66 88 L34 88 Z" {FILL_LIGHT} {S}/>
    <path d="M38 60 L20 74 L26 84" fill="none" {S}/>
    <path d="M62 60 L80 50" fill="none" {S}/>
    <path d="M76 54 L92 32" fill="none" stroke="#111" stroke-width="5" stroke-linecap="round"/>
    <path d="M70 58 L84 44" fill="none" {S}/>
    <path d="M40 88 L36 98 M60 88 L64 98" fill="none" {S}/>""",
    # Czaszka z oczodołami i szczęką, klatka z żebrami, miednica — bez tego
    # wychodził zwykły ludzik z kółkiem zamiast głowy.
    "szkielet": f"""<path d="M36 22 Q36 6 50 6 Q64 6 64 22 L64 30 Q64 36 58 36 L42 36 Q36 36 36 30 Z"
      {FILL_LIGHT} {S}/>
    <ellipse cx="44" cy="21" rx="5" ry="6" {FILL_DARK}/>
    <ellipse cx="57" cy="21" rx="5" ry="6" {FILL_DARK}/>
    <path d="M50 27 L47 32 L53 32 Z" {FILL_DARK}/>
    <path d="M43 36 L43 41 M50 36 L50 41 M57 36 L57 41" fill="none" stroke="#111" stroke-width="2.6"/>
    <path d="M50 41 L50 66" fill="none" {S}/>
    <path d="M38 46 Q50 51 62 46 M37 54 Q50 59 63 54 M39 62 Q50 66 61 62" fill="none" {S}/>
    <path d="M38 66 L62 66 L58 74 L42 74 Z" {FILL_LIGHT} {S}/>
    <path d="M45 74 L42 94 M55 74 L58 94" fill="none" {S}/>
    <path d="M38 44 L24 58 L26 72" fill="none" {S}/>
    <path d="M62 44 L78 36" fill="none" {S}/>
    <path d="M76 42 L94 10" fill="none" stroke="#111" stroke-width="5" stroke-linecap="round"/>
    <path d="M70 46 L84 32" fill="none" {S}/>""",
    "pajak": f"""<circle cx="50" cy="56" r="20" {FILL_LIGHT} {S}/>
    <circle cx="43" cy="50" r="4" {FILL_DARK}/><circle cx="57" cy="50" r="4" {FILL_DARK}/>
    <path d="M30 44 L10 28 M30 56 L8 56 M30 68 L12 84
             M70 44 L90 28 M70 56 L92 56 M70 68 L88 84" fill="none" {S}/>""",
    "ghul": f"""<path d="M32 24 Q32 6 50 6 Q68 6 68 24 Q68 38 58 44 L42 44 Q32 38 32 24 Z"
      {FILL_LIGHT} {S}/>
    <ellipse cx="42" cy="24" rx="6" ry="7" {FILL_DARK}/>
    <ellipse cx="59" cy="24" rx="6" ry="7" {FILL_DARK}/>
    <path d="M42 40 Q50 52 58 40 Z" {FILL_DARK}/>
    <path d="M30 56 Q50 46 70 56 L74 92 L26 92 Z" {FILL_LIGHT} {S}/>
    <path d="M34 64 Q50 70 66 64 M33 74 Q50 80 67 74" fill="none" {S}/>
    <path d="M31 60 L12 76 L20 88" fill="none" stroke="#111" stroke-width="7"
      stroke-linecap="round" stroke-linejoin="round"/>
    <path d="M69 60 L88 76 L80 88" fill="none" stroke="#111" stroke-width="7"
      stroke-linecap="round" stroke-linejoin="round"/>
    <path d="M20 88 L12 98 M20 88 L22 100 M20 88 L30 96" fill="none" {S}/>
    <path d="M80 88 L88 98 M80 88 L78 100 M80 88 L70 96" fill="none" {S}/>""",
    "pancerz": f"""<path d="M34 20 Q34 6 50 6 Q66 6 66 20 L66 34 Q66 40 58 40 L42 40 Q34 40 34 20 Z"
      {FILL_LIGHT} {S}/>
    <path d="M40 22 L60 22 L60 28 L40 28 Z" {FILL_DARK}/>
    <path d="M50 30 L50 40" fill="none" stroke="#111" stroke-width="2.4"/>
    <path d="M50 6 L50 0 M44 2 L50 8 L56 2" fill="none" {S}/>
    <path d="M22 52 Q22 42 34 42 L66 42 Q78 42 78 52 L80 70 L20 70 Z" {FILL_LIGHT} {S}/>
    <path d="M50 44 L50 70" fill="none" stroke="#111" stroke-width="2.4"/>
    <path d="M32 50 Q40 56 32 62 M68 50 Q60 56 68 62" fill="none" {S}/>
    <path d="M22 72 L78 72 L74 88 L26 88 Z" {FILL_LIGHT} {S}/>
    <path d="M38 72 L36 88 M62 72 L64 88" fill="none" stroke="#111" stroke-width="2.4"/>
    <path d="M20 56 L8 70 L14 82" fill="none" {S}/>
    <path d="M80 56 L92 68" fill="none" {S}/>
    <path d="M88 74 L88 24" fill="none" stroke="#111" stroke-width="5" stroke-linecap="round"/>
    <path d="M80 30 L96 30" fill="none" {S}/>""",
    "mimik": f"""<path d="M14 88 L86 88 L86 58 L14 58 Z" {FILL_LIGHT} {S}/>
    <path d="M14 58 Q18 24 50 22 Q82 24 86 58" {FILL_LIGHT} {S}/>
    <path d="M20 58 L28 46 L36 58 L44 44 L52 58 L60 44 L68 58 L76 46 L82 58" fill="none" {S}/>
    <path d="M20 88 L28 76 L36 88 L44 74 L52 88 L60 74 L68 88 L76 76 L82 88" fill="none" {S}/>
    <ellipse cx="50" cy="70" rx="14" ry="6" {FILL_DARK}/>
    <circle cx="34" cy="36" r="4.5" {FILL_DARK}/><circle cx="66" cy="36" r="4.5" {FILL_DARK}/>
    <path d="M14 74 L86 74" fill="none" stroke="#111" stroke-width="2.2"/>
    <path d="M24 88 L20 98 M76 88 L80 98" fill="none" {S}/>
    <path d="M16 98 L28 98 M72 98 L84 98" fill="none" {S}/>""",
    # Barczysta sylwetka w hełmie z halabardą — boss ma się różnić od reszty
    # masą, a nie tylko liczbą serc.
    "straznik": f"""<path d="M18 40 Q18 26 34 24 L66 24 Q82 26 82 40 L84 66 L16 66 Z" {FILL_LIGHT} {S}/>
    <path d="M34 24 Q34 6 50 6 Q66 6 66 24 Z" {FILL_LIGHT} {S}/>
    <path d="M38 16 L48 16 M52 16 L62 16" fill="none" stroke="#111" stroke-width="6"/>
    <path d="M50 6 L50 0" fill="none" {S}/>
    <path d="M24 66 L76 66 L70 94 L30 94 Z" {FILL_LIGHT} {S}/>
    <path d="M50 66 L50 94" fill="none" stroke="#111" stroke-width="2.6"/>
    <path d="M16 46 L6 52 L10 78" fill="none" {S}/>
    <path d="M84 46 L94 52" fill="none" {S}/>
    <path d="M88 96 L88 18" fill="none" stroke="#111" stroke-width="5" stroke-linecap="round"/>
    <path d="M88 18 L76 6 L96 2 Z" {FILL_LIGHT} {S}/>""",
    "klucz": f"""<circle cx="34" cy="42" r="16" fill="none" {S}/>
    <path d="M48 48 L86 78 M74 68 L68 78 M82 74 L76 84" fill="none" {S}/>""",
    "mikstura": f"""<path d="M40 20 L40 40 L26 74 Q26 90 50 90 Q74 90 74 74 L60 40 L60 20 Z" {FILL_LIGHT} {S}/>
    <path d="M34 20 L66 20" fill="none" {S}/>
    <path d="M30 66 Q50 58 70 66 L74 74 Q74 90 50 90 Q26 90 26 74 Z" {FILL_DARK}/>""",
    "monety": f"""<ellipse cx="38" cy="70" rx="24" ry="10" {FILL_LIGHT} {S}/>
    <ellipse cx="38" cy="58" rx="24" ry="10" {FILL_LIGHT} {S}/>
    <ellipse cx="68" cy="76" rx="20" ry="9" {FILL_LIGHT} {S}/>""",
    "ekwipunek": f"""<path d="M50 12 L78 26 L78 56 Q78 82 50 92 Q22 82 22 56 L22 26 Z" {FILL_LIGHT} {S}/>
    <path d="M50 30 L50 74 M34 48 L66 48" fill="none" {S}/>""",
    "oltarz": f"""<path d="M24 88 L76 88 L70 60 L30 60 Z" {FILL_LIGHT} {S}/>
    <path d="M34 60 Q50 34 66 60" fill="none" {S}/>
    <circle cx="50" cy="28" r="12" {FILL_LIGHT} {S}/>
    <path d="M50 8 L50 16 M30 28 L38 28 M62 28 L70 28" fill="none" {S}/>""",
    # Postać w kapturze z towarem, nie stragan: gracz spotyka człowieka,
    # a nie mebel, i tak samo powinien go widzieć.
    "handlarz": f"""<path d="M50 8 Q68 8 70 28 Q70 36 62 38 L38 38 Q30 36 30 28 Q32 8 50 8 Z"
      {FILL_LIGHT} {S}/>
    <path d="M38 30 Q50 38 62 30 Q60 20 50 20 Q40 20 38 30 Z" {FILL_DARK}/>
    <path d="M30 40 Q50 34 70 40 L76 88 L24 88 Z" {FILL_LIGHT} {S}/>
    <path d="M50 40 L50 88" fill="none" stroke="#111" stroke-width="2.4"/>
    <path d="M30 48 L16 62 L22 72" fill="none" {S}/>
    <path d="M70 48 L84 62 L78 72" fill="none" {S}/>
    <ellipse cx="22" cy="76" rx="10" ry="7" {FILL_LIGHT} {S}/>
    <path d="M76 68 L92 68 L88 84 L80 84 Z" {FILL_LIGHT} {S}/>
    <path d="M80 62 L88 62" fill="none" {S}/>""",
    "pulapka": f"""<path d="M12 78 L50 18 L88 78 Z" {FILL_LIGHT} {S}/>
    <path d="M50 40 L50 60" fill="none" {S}/>
    <circle cx="50" cy="70" r="4" {FILL_DARK}/>""",
    # Schody w górę: kolejne stopnie coraz węższe i wyżej, nad nimi światło.
    # Wcześniej był to prostokąt z kropką, który z niczym się nie kojarzył.
    "wyjscie": f"""<path d="M4 96 L4 82 L22 82 L22 68 L38 68 L38 54 L54 54 L54 40 L70 40 L70 26 L96 26"
      fill="none" {S}/>
    <path d="M4 96 L96 96 L96 26" fill="none" {S}/>
    <path d="M22 82 L22 96 M38 68 L38 96 M54 54 L54 96 M70 40 L70 96" fill="none"
      stroke="#111" stroke-width="2.4"/>
    <path d="M50 18 L50 4 M30 20 L24 8 M70 20 L76 8 M16 24 L6 16 M84 24 L94 16"
      fill="none" {S}/>""",
    # --- rekwizyty pustych pokoi (patrz EMPTY_ROOM_FLAVOR) ---
    "but": f"""<path d="M18 78 Q18 56 30 54 L44 54 Q48 66 62 70 L80 76 Q86 78 86 84 L86 88 L18 88 Z"
      {FILL_LIGHT} {S}/>
    <path d="M18 80 L86 80" fill="none" stroke="#111" stroke-width="2.4"/>
    <path d="M32 56 L36 68 M42 58 L46 68" fill="none" stroke="#111" stroke-width="2.4"/>""",
    "zaciek": f"""<path d="M20 8 Q24 40 18 62 Q16 76 22 88" fill="none" {S}/>
    <path d="M40 6 Q46 34 40 54 Q36 70 42 84" fill="none" {S}/>
    <path d="M62 10 Q66 38 60 58 Q57 74 63 90" fill="none" {S}/>
    <path d="M82 8 Q86 32 80 50 Q77 66 83 80" fill="none" {S}/>
    <ellipse cx="24" cy="92" rx="10" ry="4" {FILL_DARK}/>
    <ellipse cx="62" cy="94" rx="8" ry="3.5" {FILL_DARK}/>""",
    "kreski": f"""<path d="M12 24 L12 62 M26 24 L26 62 M40 24 L40 62 M54 24 L54 62
             M6 58 L60 28" fill="none" {S}/>
    <path d="M70 24 L70 62 M84 24 L84 62" fill="none" {S}/>""",
    "kaluza": f"""<path d="M10 66 Q6 50 30 46 Q54 42 74 50 Q94 58 88 70 Q80 84 48 84 Q16 82 10 66 Z"
      {FILL_LIGHT} {S}/>
    <path d="M28 60 Q44 54 62 60 M36 72 Q52 68 68 72" fill="none" stroke="#111" stroke-width="2.2"/>""",
    "strzala": f"""<path d="M8 66 L84 50" fill="none" {S}/>
    <path d="M84 50 L66 42 L68 56 Z" {FILL_LIGHT} {S}/>
    <path d="M8 66 L20 58 M8 66 L20 74" fill="none" {S}/>
    <path d="M44 58 L40 74" fill="none" stroke="#111" stroke-width="2.4"/>""",
    "klatka": f"""<path d="M18 30 L82 30 L82 88 L18 88 Z" fill="none" {S}/>
    <path d="M32 30 L32 88 M46 30 L46 88 M60 30 L60 88" fill="none" stroke="#111" stroke-width="2.6"/>
    <path d="M74 30 L96 44 L96 88 L74 88" fill="none" {S}/>
    <path d="M50 18 Q50 8 62 8" fill="none" {S}/>""",
    "dym": f"""<path d="M34 88 Q22 68 38 54 Q54 40 42 22 Q36 12 46 4" fill="none" {S}/>
    <path d="M62 88 Q52 70 66 58 Q80 46 70 30" fill="none" {S}/>""",
    "wiadro": f"""<path d="M22 46 L78 46 L70 92 L30 92 Z" {FILL_LIGHT} {S}/>
    <path d="M34 46 L38 20 L62 20 L66 46" {FILL_LIGHT} {S}/>
    <path d="M26 62 L74 62" fill="none" stroke="#111" stroke-width="2.4"/>
    <path d="M30 20 Q50 6 70 20" fill="none" {S}/>""",
    "korzenie": f"""<path d="M6 6 Q20 26 16 48 Q14 62 24 74" fill="none" {S}/>
    <path d="M30 4 Q38 28 34 46 M34 46 Q30 62 40 72 M34 46 Q46 54 48 68" fill="none" {S}/>
    <path d="M64 6 Q68 30 60 44 Q54 56 62 70" fill="none" {S}/>
    <path d="M90 4 Q84 24 88 44" fill="none" {S}/>""",
    "kosci": f"""<path d="M14 62 L62 62" fill="none" stroke="#111" stroke-width="7" stroke-linecap="round"/>
    <circle cx="12" cy="58" r="7" {FILL_LIGHT} {S}/><circle cx="12" cy="68" r="7" {FILL_LIGHT} {S}/>
    <circle cx="64" cy="58" r="7" {FILL_LIGHT} {S}/><circle cx="64" cy="68" r="7" {FILL_LIGHT} {S}/>
    <path d="M26 82 L74 82" fill="none" stroke="#111" stroke-width="6" stroke-linecap="round"/>
    <circle cx="24" cy="79" r="6" {FILL_LIGHT} {S}/><circle cx="76" cy="85" r="6" {FILL_LIGHT} {S}/>""",
    "krag": f"""<ellipse cx="50" cy="66" rx="42" ry="20" fill="none" {S}/>
    <ellipse cx="50" cy="66" rx="30" ry="13" fill="none" stroke="#111" stroke-width="2.4"/>
    <path d="M50 48 L50 84 M22 60 L78 72 M22 72 L78 60" fill="none" stroke="#111" stroke-width="2.2"/>""",
    "stopa": f"""<path d="M16 88 L16 66 Q16 58 26 58 L64 58 Q78 58 82 68 L86 88 Z" {FILL_LIGHT} {S}/>
    <path d="M26 58 L26 44 M40 58 L41 42 M54 58 L56 44 M68 60 L71 48" fill="none" {S}/>
    <path d="M16 78 L86 78" fill="none" stroke="#111" stroke-width="2.2"/>""",
    "pajeczyna": f"""<path d="M4 4 L74 62 M50 4 L58 66 M96 6 L62 60 M4 50 L58 62" fill="none"
      stroke="#111" stroke-width="2.4"/>
    <path d="M20 14 Q40 26 34 46 M36 10 Q52 26 44 50 M64 12 Q58 32 48 44" fill="none"
      stroke="#111" stroke-width="2.2"/>
    <path d="M30 40 Q50 46 68 36" fill="none" stroke="#111" stroke-width="2.2"/>""",
    "pochodnia": f"""<path d="M40 34 L60 34 L56 92 L44 92 Z" {FILL_LIGHT} {S}/>
    <path d="M32 40 L68 40" fill="none" {S}/>
    <path d="M50 4 Q66 20 58 34 L42 34 Q34 20 50 4 Z" {FILL_DARK}/>
    <path d="M28 48 L14 48 L14 88" fill="none" {S}/>""",
    "napis": f"""<path d="M10 30 L10 60 M10 30 L26 30 L26 44 L10 44 M18 44 L28 60" fill="none" {S}/>
    <path d="M38 60 L48 28 L58 60 M42 50 L54 50" fill="none" {S}/>
    <path d="M70 28 L70 52 Q70 60 80 60 Q90 60 90 52 L90 28" fill="none" {S}/>
    <path d="M8 74 L92 74" fill="none" stroke="#111" stroke-width="2.2"/>
    <path d="M14 86 L34 86 M42 86 L60 86 M68 86 L86 86" fill="none" stroke="#111" stroke-width="2"/>""",
    "stolek": f"""<path d="M12 46 L74 30 L84 44 L22 60 Z" {FILL_LIGHT} {S}/>
    <path d="M22 60 L30 92 M78 40 L88 74 M40 54 L46 88" fill="none" {S}/>
    <path d="M34 78 L54 72 M50 62 L82 54" fill="none" stroke="#111" stroke-width="2.4"/>""",
    "dziura": f"""<path d="M22 88 Q22 40 50 40 Q78 40 78 88 Z" {FILL_DARK}/>
    <path d="M22 88 Q22 40 50 40 Q78 40 78 88" fill="none" {S}/>
    <path d="M8 88 L92 88" fill="none" {S}/>
    <path d="M14 80 Q20 70 12 62 M88 78 Q82 68 90 60" fill="none" stroke="#111" stroke-width="2.2"/>""",
    "plyta": f"""<path d="M12 62 L50 44 L88 62 L50 82 Z" {FILL_LIGHT} {S}/>
    <path d="M12 62 L12 70 L50 90 L88 70 L88 62" fill="none" {S}/>
    <path d="M30 58 L58 72 M44 50 L72 64" fill="none" stroke="#111" stroke-width="2.2"/>""",
}

_INNER_SVG = re.compile(r"<svg[^>]*>(.*)</svg>", re.IGNORECASE | re.DOTALL)


def _load_sprite(sprite_id: str) -> str | None:
    """Podmieniony rysunek z dysku ma pierwszeństwo nad figurą z kodu."""
    path = SPRITE_DIR / f"{sprite_id}.svg"
    if not path.exists():
        return PLACEHOLDERS.get(sprite_id)

    raw = path.read_text(encoding="utf-8")
    # Bierzemy samą zawartość, bo <svg> w <svg> psuje skalowanie w druku.
    match = _INNER_SVG.search(raw)
    return match.group(1) if match else raw


def sprite_svg(sprite_id: str, placement: str = "creature") -> str:
    """
    Sylwetka osadzona w układzie współrzędnych korytarza.

    Pod spodem kładziemy cień: bez niego figura wygląda jak naklejka na ścianie,
    a nie jak coś, co stoi w korytarzu kilka kroków przed graczem.
    """
    art = _load_sprite(sprite_id)
    if art is None:
        return ""

    box = BOXES[placement]
    scale = box.size / 100
    shadow = (
        f'<ellipse cx="{num(VIEW_WIDTH / 2)}" cy="{fixed(box.y + box.size, 1)}" '
        f'rx="{fixed(box.size * 0.4, 1)}" ry="{fixed(box.size * 0.075, 1)}" '
        'fill="#000" opacity="0.15"/>'
        if box.shadow
        else ""
    )

    return (
        shadow
        + f'<g transform="translate({num(box.x)} {num(box.y)}) '
        f'scale({fixed(scale, 4)})">{art}</g>'
    )


def has_sprite(sprite_id: str) -> bool:
    return _load_sprite(sprite_id) is not None
