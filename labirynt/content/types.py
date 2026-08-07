"""
Typy domenowe treści gry — wspólne dla rozmieszczania, walidacji i renderu.

Unie z TypeScriptu odwzorowane są dataclassami z polem rozróżniającym
(`kind` albo `type`), bo cały kod niżej rozgałęzia się właśnie po nim,
a nie po klasie — i tak samo robi walidator, gdy porównuje treść pola
z tym, co narysowano na stronie.
"""

from __future__ import annotations

from dataclasses import dataclass, field

# ------------------------------------------------------------------ #
# Walka                                                               #
# ------------------------------------------------------------------ #


@dataclass(frozen=True, slots=True)
class CombatOutcome:
    """Wynik jednego rzutu k6 w walce. Sześć takich wyników tworzy pasek na stronie."""

    kind: str  # 'damage' | 'miss' | 'hit'
    hp: int = 0
    hearts: int = 0


def damage(hp: int) -> CombatOutcome:
    return CombatOutcome("damage", hp=hp)


MISS = CombatOutcome("miss")


def hit(hearts: int = 1) -> CombatOutcome:
    return CombatOutcome("hit", hearts=hearts)


#: Pasek walki: dokładnie 6 pól, indeks 0 = oczko ⚀.
CombatStrip = tuple[CombatOutcome, ...]


@dataclass(frozen=True, slots=True)
class Monster:
    id: str
    name: str
    #: Jedno-dwuzdaniowy tekst pod obrazkiem.
    flavor: str
    hearts: int
    strip: CombatStrip
    #: Nagroda w monetach za pokonanie.
    loot: int
    #: Nazwa pliku sprite'a w labirynt/art/sprites.
    sprite: str
    tier: str  # 'weak' | 'normal' | 'strong' | 'boss'


# ------------------------------------------------------------------ #
# Przedmioty i oferty                                                 #
# ------------------------------------------------------------------ #


@dataclass(frozen=True, slots=True)
class Item:
    kind: str  # 'key' | 'potion' | 'coins' | 'gear'
    lock: int = 0
    heal: int = 0
    amount: int = 0
    id: str = ""
    name: str = ""
    effect: str = ""


def key_item(lock: int) -> Item:
    return Item("key", lock=lock)


def potion_item(heal: int) -> Item:
    return Item("potion", heal=heal)


def coins_item(amount: int) -> Item:
    return Item("coins", amount=amount)


def gear_item(id: str, name: str, effect: str) -> Item:
    return Item("gear", id=id, name=name, effect=effect)


@dataclass(frozen=True, slots=True)
class MerchantOffer:
    """
    Pozycja w ofercie handlarza. Każda ma własny checkbox na stronie, bo gracz
    może kupić jedną rzecz, a po drugą wrócić później z pełniejszą sakiewką.
    """

    kind: str  # 'potion' | 'heal' | 'gear'
    price: int
    heal: int = 0
    id: str = ""
    name: str = ""
    effect: str = ""


def offer_name(offer: MerchantOffer) -> str:
    if offer.kind == "potion":
        return "MIKSTURA"
    if offer.kind == "heal":
        return "OPATRUNEK"
    return offer.name


def offer_description(offer: MerchantOffer) -> str:
    if offer.kind == "potion":
        return f"Wypij, kiedy chcesz: +{offer.heal} HP."
    if offer.kind == "heal":
        return "Handlarz opatruje cię na miejscu: uzupełnij HP do pełna."
    return offer.effect


# ------------------------------------------------------------------ #
# Zawartość pola                                                      #
# ------------------------------------------------------------------ #

#: Gdzie w kadrze ląduje sylwetka.
#:
#: `creature` stoi na wprost gracza i dominuje scenę. `floor` to drobiazg pod
#: nogami — but, wiadro, kości. `wall` to coś na ścianie w głębi: zacieki,
#: kreski, pochodnia. Bez tego podziału każdy rekwizyt wychodził wielkości
#: potwora i drobna wzmianka w tekście robiła się głównym bohaterem strony.
SpritePlacement = str  # 'creature' | 'floor' | 'wall'


@dataclass(frozen=True, slots=True)
class CellContent:
    """Zawartość pola labiryntu — to, co gracz zastaje po wejściu."""

    type: str  # 'empty' | 'start' | 'exit' | 'monster' | 'item' | 'trap' | 'shrine' | 'merchant'
    flavor: str = ""
    sprite: str | None = None
    placement: SpritePlacement | None = None
    monster: Monster | None = None
    item: Item | None = None
    name: str = ""
    damage: int = 0
    offers: tuple[MerchantOffer, ...] = field(default_factory=tuple)


def empty_content(
    flavor: str, sprite: str | None = None, placement: SpritePlacement | None = None
) -> CellContent:
    return CellContent("empty", flavor=flavor, sprite=sprite, placement=placement)


START_CONTENT = CellContent("start")
EXIT_CONTENT = CellContent("exit")


def monster_content(monster: Monster) -> CellContent:
    return CellContent("monster", monster=monster)


def item_content(item: Item, flavor: str) -> CellContent:
    return CellContent("item", item=item, flavor=flavor)


def trap_content(name: str, flavor: str, damage: int) -> CellContent:
    return CellContent("trap", name=name, flavor=flavor, damage=damage)


def shrine_content(flavor: str) -> CellContent:
    return CellContent("shrine", flavor=flavor)


def merchant_content(flavor: str, offers: list[MerchantOffer]) -> CellContent:
    return CellContent("merchant", flavor=flavor, offers=tuple(offers))


def needs_checkbox(content: CellContent) -> bool:
    """
    Czy zawartość wymaga jednego checkboxa na stronie.
    Handlarz go nie ma — jego pozycje odhacza się osobno, każdą własnym polem.
    """
    return content.type in ("monster", "item", "trap", "shrine")


def final_score(coins: int, hp: int) -> int:
    """
    Wynik końcowy wpisywany na stronie zwycięstwa.

    Monety same w sobie nie dawały nic — gracz kończył grę z czterdziestoma
    i jednym handlarzem w zasięgu. Jako część wyniku dają powód, by zboczyć
    z trasy po skarb, i sens powtórnemu przejściu tego samego egzemplarza.
    """
    return coins + hp * 2


SCORE_FORMULA = "monety + 2 × pozostałe HP"


def checkbox_label(content: CellContent) -> str | None:
    """Etykieta checkboxa — po polsku, w trybie rozkazującym do gracza."""
    if content.type == "monster":
        return "Pokonany — zaznacz na mapie"
    if content.type == "item":
        assert content.item is not None
        return (
            "Klucz zabrany i zaznaczony na mapie"
            if content.item.kind == "key"
            else "Zabrane — zaznacz na mapie"
        )
    if content.type == "trap":
        return "Pułapka rozbrojona — już nie działa"
    if content.type == "shrine":
        return "Ołtarz wykorzystany"
    return None
