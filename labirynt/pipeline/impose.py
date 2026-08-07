"""
Imposycja: cztery strony A6 na arkuszu A4.

Domyślny układ to **cut-stack**. Drukujesz wszystkie arkusze, układasz je
w stos, tniesz na krzyż i dostajesz cztery słupki — po położeniu jednego na
drugim strony są już po kolei. Alternatywa ("kolejność czytania") kładzie
strony 1-2-3-4 na jednym arkuszu, przez co po pocięciu trzeba je układać
ręcznie; zostawiona pod flagą, bo bywa wygodniejsza przy kilku kartkach.

A6 to dokładnie ćwiartka A4, więc zawartość wypełnia arkusz bez marginesu.
Linie cięcia rysujemy jako krótkie kreski przy krawędziach — na tyle jasne,
żeby nie raziły, gdy zostaną na gotowej karcie.

Każda strona A6 trafia na arkusz jako **Form XObject**, czyli gotowy klocek
z własnymi zasobami, wstawiany jedną macierzą przekształcenia. Scalanie
strumieni treści (`merge_transformed_page`) dawało ten sam obraz, ale kopiowało
zasoby — przede wszystkim podzbiory fontów — raz na każdy arkusz i plik puchł
z dwóch megabajtów do dwudziestu sześciu.
"""

from __future__ import annotations

import math
import zlib
from pathlib import Path

from pypdf import PdfReader, PdfWriter
from pypdf._page import PageObject
from pypdf.generic import (
    ArrayObject,
    DecodedStreamObject,
    DictionaryObject,
    FloatObject,
    IndirectObject,
    NameObject,
    NumberObject,
)

MM = 2.834645
A6_WIDTH = 105 * MM
A6_HEIGHT = 148 * MM
A4_WIDTH = 210 * MM
A4_HEIGHT = 297 * MM

MARGIN_Y = (A4_HEIGHT - A6_HEIGHT * 2) / 2
TICK = 3 * MM

ImposeMode = str  # 'cut-stack' | 'reading'

#: Pozycje ćwiartek na arkuszu, w kolejności: lewa górna, prawa górna, lewa dolna, prawa dolna.
QUADRANTS = [
    (0.0, MARGIN_Y + A6_HEIGHT),
    (A6_WIDTH, MARGIN_Y + A6_HEIGHT),
    (0.0, MARGIN_Y),
    (A6_WIDTH, MARGIN_Y),
]


def quadrant_page_index(mode: ImposeMode, sheet: int, quadrant: int, sheets: int) -> int:
    """
    Który indeks strony (0-based) ląduje w danej ćwiartce danego arkusza.

    Wydzielone osobno, bo to jedyne miejsce, gdzie łatwo o pomyłkę nie do
    wykrycia inaczej niż przez wydrukowanie i pocięcie stu kartek. Własność,
    która musi zachodzić dla 'cut-stack': słupek spod ćwiartki q zawiera strony
    q·S … q·S+S−1 w kolejności arkuszy, więc położenie słupków jeden na drugim
    daje ciąg 1..N.
    """
    return quadrant * sheets + sheet if mode == "cut-stack" else sheet * 4 + quadrant


def impose_four_up(
    source_path: str | Path, output_path: str | Path, mode: ImposeMode = "cut-stack"
) -> tuple[int, int]:
    """Zwraca (liczba arkuszy, liczba stron źródłowych)."""
    reader = PdfReader(str(source_path))
    pages = reader.pages
    page_count = len(pages)
    sheets = math.ceil(page_count / 4)

    writer = PdfWriter()
    embedded = [_embed_page(writer, page) for page in pages]

    for sheet in range(sheets):
        target = writer.add_blank_page(width=A4_WIDTH, height=A4_HEIGHT)
        xobjects = DictionaryObject()
        operations: list[str] = []

        for quadrant in range(4):
            index = quadrant_page_index(mode, sheet, quadrant, sheets)
            if index >= page_count:
                continue

            box = pages[index].mediabox
            scale_x = A6_WIDTH / float(box.width)
            scale_y = A6_HEIGHT / float(box.height)
            x, y = QUADRANTS[quadrant]

            name = f"/Strona{quadrant}"
            xobjects[NameObject(name)] = embedded[index]
            operations.append(
                f"q {scale_x:.6f} 0 0 {scale_y:.6f} {x:.4f} {y:.4f} cm {name} Do Q"
            )

        target[NameObject("/Resources")][NameObject("/XObject")] = xobjects
        operations.extend(_cut_marks())
        _set_contents(writer, target, "\n".join(operations))

    with open(output_path, "wb") as handle:
        writer.write(handle)

    return sheets, page_count


def _embed_page(writer: PdfWriter, page: PageObject) -> IndirectObject:
    """Strona źródłowa jako klocek do wstawienia — treść i zasoby w jednym obiekcie."""
    box = page.mediabox

    stream = DecodedStreamObject()
    stream.set_data(zlib.compress(page._get_contents_as_bytes() or b"", 9))
    stream[NameObject("/Filter")] = NameObject("/FlateDecode")
    stream[NameObject("/Type")] = NameObject("/XObject")
    stream[NameObject("/Subtype")] = NameObject("/Form")
    stream[NameObject("/FormType")] = NumberObject(1)
    stream[NameObject("/BBox")] = ArrayObject(
        [
            FloatObject(float(box.left)),
            FloatObject(float(box.bottom)),
            FloatObject(float(box.right)),
            FloatObject(float(box.top)),
        ]
    )

    resources = page.get("/Resources")
    stream[NameObject("/Resources")] = (
        resources.clone(writer) if resources is not None else DictionaryObject()
    )

    return writer._add_object(stream)


def _cut_marks() -> list[str]:
    """Krótkie kreski przy krawędziach wskazujące, gdzie prowadzić nóż."""
    mid_x = A6_WIDTH
    mid_y = MARGIN_Y + A6_HEIGHT

    segments: list[tuple[float, float, float, float]] = [
        # Pionowe cięcie przez środek arkusza.
        (mid_x, A4_HEIGHT, mid_x, A4_HEIGHT - TICK),
        (mid_x, 0, mid_x, TICK),
    ]

    # Poziome cięcie oraz obcięcie górnego i dolnego marginesu.
    for y in (mid_y, MARGIN_Y, MARGIN_Y + A6_HEIGHT * 2):
        segments.append((0, y, TICK, y))
        segments.append((A4_WIDTH - TICK, y, A4_WIDTH, y))

    lines = ["q 0.65 0.65 0.65 RG 0.4 w"]
    lines.extend(f"{x1:.4f} {y1:.4f} m {x2:.4f} {y2:.4f} l" for x1, y1, x2, y2 in segments)
    lines.append("S Q")
    return lines


def _set_contents(writer: PdfWriter, page: PageObject, operations: str) -> None:
    stream = DecodedStreamObject()
    stream.set_data(zlib.compress(operations.encode("latin-1"), 9))
    stream[NameObject("/Filter")] = NameObject("/FlateDecode")
    page[NameObject("/Contents")] = writer._add_object(stream)
