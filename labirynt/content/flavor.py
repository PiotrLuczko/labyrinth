"""
Teksty klimatyczne. Puste pola to większość labiryntu, więc bez tego gra
byłaby ścianą powtórzeń "korytarz ciągnie się dalej".

Zasada: jedno-dwa zdania, teraźniejszość, druga osoba. Żart co kilka pokoi,
nie co pokój — inaczej przestaje być żartem.
"""

from __future__ import annotations

from dataclasses import dataclass

from .types import SpritePlacement


@dataclass(frozen=True, slots=True)
class RoomFlavor:
    """
    Opis pustego pokoju razem z rekwizytem, który mu odpowiada.

    Tekst i rysunek muszą mówić to samo: jeśli strona pisze o pozostawionym
    bucie, ten but ma leżeć na obrazku. Inaczej opis czyta się jak podpis pod
    cudzym zdjęciem, a gracz przestaje ufać temu, co widzi.

    Teksty czysto nastrojowe (cisza, przeciąg, kurz) zostają bez rekwizytu —
    dorysowywanie im czegokolwiek byłoby zmyślaniem.
    """

    text: str
    sprite: str | None = None
    placement: SpritePlacement | None = None


EMPTY_ROOM_FLAVOR: tuple[RoomFlavor, ...] = (
    RoomFlavor("Kurz, chłód i echo twoich kroków. Nic więcej."),
    RoomFlavor(
        "Ktoś wydrapał na ścianie kreski. Naliczyłeś czterdzieści dwie.",
        sprite="kreski",
        placement="wall",
    ),
    RoomFlavor(
        "Kałuża wody odbija sufit. Sufitu nie widać.", sprite="kaluza", placement="floor"
    ),
    RoomFlavor("Przeciąg. Skądś tu wieje — to znaczy, że gdzieś jest wyjście."),
    RoomFlavor("Na posadzce leży złamana strzała. Stara.", sprite="strzala", placement="floor"),
    RoomFlavor("Ściany są tu gładsze. Ktoś je kiedyś obrabiał."),
    RoomFlavor("Pusta klatka. Drzwiczki otwarte od środka.", sprite="klatka", placement="floor"),
    RoomFlavor("Zapach dymu, choć nigdzie nie ma ognia.", sprite="dym", placement="wall"),
    RoomFlavor(
        "Pod ścianą stoi wiadro. W wiadrze jest drugie wiadro.",
        sprite="wiadro",
        placement="floor",
    ),
    RoomFlavor(
        "Zeschnięte korzenie wciskają się między kamienie sufitu.",
        sprite="korzenie",
        placement="wall",
    ),
    RoomFlavor(
        "Ktoś tu jadł. Kości są ułożone zbyt starannie.",
        sprite="kosci",
        placement="floor",
    ),
    RoomFlavor(
        "Na podłodze narysowano kredą krąg. Kreda jest jeszcze świeża.",
        sprite="krag",
        placement="floor",
    ),
    RoomFlavor("Cisza jest tu gęstsza niż w poprzednim korytarzu."),
    RoomFlavor(
        "Fragment posągu: sama stopa, w sandale, dwa razy większa od twojej.",
        sprite="stopa",
        placement="floor",
    ),
    RoomFlavor(
        "Pajęczyny zerwane niedawno. Przez coś dużego.",
        sprite="pajeczyna",
        placement="wall",
    ),
    RoomFlavor(
        "Wypalona pochodnia w uchwycie. Ciepła.",
        sprite="pochodnia",
        placement="wall",
    ),
    RoomFlavor("Drobinki kurzu wiszą w powietrzu, jakby zapomniały opadać."),
    RoomFlavor(
        "Na ścianie napis: „ZAWRÓĆ\". Poniżej, inną ręką: „NIE SŁUCHAJ GO\".",
        sprite="napis",
        placement="wall",
    ),
    RoomFlavor(
        "Przewrócony stołek. Nogi wyszczerbione zębami.",
        sprite="stolek",
        placement="floor",
    ),
    RoomFlavor(
        "Tu posadzka lekko opada. Coś ciekło tędy latami.",
        sprite="zaciek",
        placement="wall",
    ),
    RoomFlavor(
        "Szczurza dziura wielkości twojej głowy. Pusta. Na razie.",
        sprite="dziura",
        placement="wall",
    ),
    RoomFlavor("Sklepienie jest tu wyższe. Nie widzisz, gdzie się kończy."),
    RoomFlavor("Ktoś zostawił but. Jeden. Prawy.", sprite="but", placement="floor"),
    RoomFlavor(
        "Kamień pod stopą chrzęści inaczej niż reszta. Nie naciskaj.",
        sprite="plyta",
        placement="floor",
    ),
)


@dataclass(frozen=True, slots=True)
class Trap:
    name: str
    flavor: str
    damage: int


TRAPS: tuple[Trap, ...] = (
    Trap(
        "ZAPADNIA",
        "Posadzka ustępuje pod stopą. Lądujesz piętro niżej i wracasz obolały.",
        2,
    ),
    Trap("KOLCE", "Ze ściany wystrzeliwują żelazne bolce. Zdążyłeś się cofnąć. Prawie.", 2),
    Trap(
        "TRUJĄCY GAZ",
        "Z pęknięcia w posadzce syczy zielonkawy dym. Wstrzymujesz oddech o sekundę za późno.",
        1,
    ),
    Trap("SPADAJĄCY GŁAZ", "Coś się obsuwa nad tobą. Odskakujesz, ale nie cały.", 3),
    Trap(
        "LODOWATA WODA",
        "Wpadasz po pas do studzienki. Woda jest zimniejsza, niż powinna być woda.",
        1,
    ),
    Trap("RUNICZNA PUŁAPKA", "Znak na progu rozbłyska. Piecze, i to długo.", 2),
)

SHRINE_FLAVOR: tuple[str, ...] = (
    "Kamienna misa z czystą wodą. Nikt jej tu nie przyniósł, a jednak jest.",
    "Ołtarzyk z wyrytym słońcem. Ciepły w dotyku.",
    "Źródełko sączy się ze szczeliny. Woda smakuje jak sen po ciężkim dniu.",
)

MERCHANT_FLAVOR: tuple[str, ...] = (
    "W niszy siedzi zakapturzona postać z tacą fiolek. „Nie pytaj skąd. Pytaj za ile.\"",
    "Handlarz rozłożył się na kocu, jakby to był targ, a nie loch. Może dla niego jest.",
    "Starzec z wagą szalkową. Waży monety dwa razy, na wszelki wypadek.",
    "Za kratą ktoś wyciąga rękę po pieniądze. Towar podaje drugą, dłuższą.",
)

#: Ceny w monetach. Dobrane tak, by przeciętny łup starczał na dwie rzeczy.
PRICES = {"potion": 5, "heal": 8, "gear": 12}

ITEM_FLAVOR = {
    "key": "Znajdujesz KLUCZ. Otwiera drzwi oznaczone tym samym numerem.",
    "potion": "Fiolka z czerwonym płynem. Etykieta mówi: „na wszystko\".",
    "coins": "Sakiewka monet. Ktoś jej już nie potrzebuje.",
}


@dataclass(frozen=True, slots=True)
class Gear:
    id: str
    name: str
    effect: str
    flavor: str


GEAR: tuple[Gear, ...] = (
    Gear(
        id="ostrzalka",
        name="OSTRZAŁKA",
        effect="Przy wyniku ⚅ zdejmij jedno serce więcej.",
        flavor="Kamień do ostrzenia, zużyty do połowy. Wystarczy.",
    ),
    Gear(
        id="tarcza",
        name="PODNISZCZONA TARCZA",
        effect="Raz na każdą walkę zignoruj jedną ranę.",
        flavor="Wgnieciona, ale trzyma się kupy. Jak ty.",
    ),
    Gear(
        id="amulet",
        name="AMULET WYTRWAŁOŚCI",
        effect="Twój limit HP rośnie o 3. Odzyskujesz też 3 HP.",
        flavor="Zimny krążek na rzemyku. Serce bije od niego równiej.",
    ),
)
