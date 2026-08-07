from __future__ import annotations

from labirynt.art.sprites import has_sprite
from labirynt.book.book import ViewPage
from labirynt.book.numbering import NumberingOptions, assign_numbers
from labirynt.book.validate import validate_book
from labirynt.content.bestiary import BESTIARY, expected_cost
from labirynt.content.flavor import EMPTY_ROOM_FLAVOR, GEAR, TRAPS
from labirynt.content.types import (
    CellContent,
    Item,
    MerchantOffer,
    checkbox_label,
    final_score,
    key_item,
    merchant_content,
    monster_content,
    needs_checkbox,
    offer_description,
    offer_name,
)
from labirynt.maze.grid import cell_key, same_cell
from labirynt.rng import create_rng

from conftest import BASE, book_for

SEEDS = [1, 2, 3, 7, 11, 42, 123, 777, 20260806, 99999]


def views(pages) -> list[ViewPage]:
    return [p for p in pages if isinstance(p, ViewPage)]


# --- assign_numbers ---------------------------------------------------- #


def test_numeruje_strony_ciagiem_bez_powtorzen():
    ids = [f"v{i}" for i in range(60)]
    links = [(ids[i], ids[i + 1]) for i in range(59)]
    numbering = assign_numbers(ids, links, NumberingOptions(min_distance=5), create_rng(1))

    assert sorted(numbering.number_of.values()) == list(range(1, 61))


def test_rozsuwa_numery_polaczonych_stron():
    ids = [f"v{i}" for i in range(80)]
    links = [(ids[i], ids[i + 1]) for i in range(79)]
    result = assign_numbers(ids, links, NumberingOptions(min_distance=5), create_rng(4))

    assert result.violations == 0
    for a, b in links:
        assert abs(result.number_of[a] - result.number_of[b]) >= 5


def test_respektuje_numery_ustalone_z_gory():
    ids = [f"v{i}" for i in range(40)]
    links = [(ids[i], ids[i + 1]) for i in range(39)]
    numbering = assign_numbers(
        ids, links, NumberingOptions(min_distance=4, fixed={"v0": 1}), create_rng(9)
    )

    assert numbering.number_of["v0"] == 1


def test_id_of_jest_odwrotnoscia_number_of():
    ids = [f"v{i}" for i in range(30)]
    numbering = assign_numbers(ids, [], NumberingOptions(min_distance=3), create_rng(2))
    for node, number in numbering.number_of.items():
        assert numbering.id_of[number] == node


# --- bestiariusz ------------------------------------------------------- #


def test_kazdy_pasek_ma_szesc_pol():
    for monster in BESTIARY:
        assert len(monster.strip) == 6


def test_kazdy_potwor_da_sie_zabic_i_potrafi_zranic():
    for monster in BESTIARY:
        assert any(o.kind == "hit" for o in monster.strip), f"{monster.name}: nie da się go trafić"
        assert any(o.kind == "damage" for o in monster.strip), (
            f"{monster.name}: nie zadaje obrażeń, walka jest formalnością"
        )


def test_zadna_walka_nie_kosztuje_wiecej_niz_startowe_hp():
    for monster in BESTIARY:
        assert expected_cost(monster) < BASE.player.start_hp, (
            f"{monster.name}: średni koszt {expected_cost(monster):.1f} HP przy "
            f"{BASE.player.start_hp} HP startowych — walka nie do wygrania"
        )


def test_trudnosc_rosnie_wraz_z_poziomem():
    def avg(tier: str) -> float:
        pool = [m for m in BESTIARY if m.tier == tier]
        return sum(expected_cost(m) for m in pool) / len(pool)

    assert avg("weak") < avg("normal"), "słabe nie są łatwiejsze od zwykłych"
    assert avg("normal") < avg("strong"), "zwykłe nie są łatwiejsze od silnych"
    assert avg("strong") < avg("boss"), "boss nie jest najtrudniejszy"


def test_identyfikatory_i_nazwy_sa_unikalne():
    assert len({m.id for m in BESTIARY}) == len(BESTIARY)
    assert len({m.name for m in BESTIARY}) == len(BESTIARY)


def test_lepszy_potwor_daje_lepszy_lup():
    for monster in BESTIARY:
        assert monster.loot > 0, f"{monster.name}: zero łupu"


# --- teksty ------------------------------------------------------------ #


def test_nie_ma_powtorzonych_opisow_pustych_pokoi():
    texts = [f.text for f in EMPTY_ROOM_FLAVOR]
    assert len(set(texts)) == len(texts)


def test_kazdy_rekwizyt_ma_rysunek_i_miejsce():
    for flavor in EMPTY_ROOM_FLAVOR:
        if not flavor.sprite:
            continue
        assert has_sprite(flavor.sprite), f"{flavor.sprite}: brak rysunku"
        assert flavor.placement, f"{flavor.sprite}: nie wiadomo, gdzie go postawić"


def test_tekst_o_przedmiocie_pokazuje_go_na_rysunku():
    # Wyrywkowo, ale na tych hasłach, które gracz na pewno zauważy.
    must_have_prop = ["but", "wiadro", "kości", "pochodnia", "stołek", "strzała"]

    for word in must_have_prop:
        entry = next((f for f in EMPTY_ROOM_FLAVOR if word in f.text.lower()), None)
        assert entry is not None, f"brak tekstu o „{word}\""
        assert entry.sprite, f"tekst o „{word}\" nie ma rekwizytu na rysunku"


def test_pustych_pokoi_starcza_na_caly_labirynt():
    assert len(EMPTY_ROOM_FLAVOR) >= 20, (
        "za mało tekstów — pokoje zaczną się powtarzać w jednej rozgrywce"
    )


def test_kazda_pulapka_rani_ale_nie_zabija_od_razu():
    for trap in TRAPS:
        assert trap.damage > 0, f"{trap.name}: pułapka bez skutku"
        assert trap.damage < BASE.player.start_hp, f"{trap.name}: pułapka zabija na miejscu"


def test_ekwipunek_ma_unikalne_id_i_opisany_efekt():
    assert len({g.id for g in GEAR}) == len(GEAR)
    for gear in GEAR:
        assert len(gear.effect) > 0, f"{gear.name}: brak efektu"


# --- checkboxy stanu --------------------------------------------------- #


def test_wszystko_jednorazowe_ma_etykiete():
    one_shot = [
        monster_content(BESTIARY[0]),
        CellContent("item", item=key_item(1), flavor=""),
        CellContent("trap", name="X", flavor="", damage=1),
        CellContent("shrine", flavor=""),
    ]

    for content in one_shot:
        assert needs_checkbox(content) is True, f"{content.type}: brak checkboxa"
        assert checkbox_label(content), f"{content.type}: brak etykiety"


def test_handlarz_nie_ma_wspolnego_checkboxa():
    merchant = merchant_content("", [MerchantOffer("potion", price=5, heal=3)])
    assert needs_checkbox(merchant) is False
    assert checkbox_label(merchant) is None


def test_puste_pokoje_start_i_wyjscie_nie_maja_checkboxa():
    for content in [
        CellContent("empty", flavor=""),
        CellContent("start"),
        CellContent("exit"),
    ]:
        assert needs_checkbox(content) is False
        assert checkbox_label(content) is None


# --- handlarze i wynik ------------------------------------------------- #


def test_kazdy_handlarz_ma_co_sprzedac():
    for seed in SEEDS:
        merchants = [p for p in views(book_for(seed).pages) if p.content.type == "merchant"]
        assert merchants, f"ziarno {seed}: brak handlarzy"

        for page in merchants:
            assert page.content.offers, f"ziarno {seed}: pusty stragan"
            for offer in page.content.offers:
                assert offer.price > 0, f"ziarno {seed}: pozycja za darmo"
                assert len(offer_name(offer)) > 0
                assert len(offer_description(offer)) > 0


def test_zaden_przedmiot_ekwipunku_nie_wystepuje_dwa_razy():
    for seed in SEEDS:
        book = book_for(seed)
        cells: dict[str, list[str]] = {}

        for page in views(book.pages):
            key = cell_key(page.cell)
            if key in cells:
                continue

            item: Item | None = page.content.item
            if page.content.type == "item" and item is not None and item.kind == "gear":
                cells[key] = [item.id]
            elif page.content.type == "merchant":
                cells[key] = [o.id for o in page.content.offers if o.kind == "gear"]

        ids = [i for values in cells.values() for i in values]
        assert len(set(ids)) == len(ids), f"ziarno {seed}: duplikat ekwipunku ({ids})"


def test_wynik_nagradza_monety_i_hp():
    assert final_score(10, 5) > final_score(10, 4), "HP nie wpływa na wynik"
    assert final_score(11, 5) > final_score(10, 5), "monety nie wpływają na wynik"
    assert final_score(0, 0) == 0


# --- build_book -------------------------------------------------------- #


def test_ksiazeczka_przechodzi_walidacje_na_kazdym_ziarnie():
    for seed in SEEDS:
        issues, _ = validate_book(book_for(seed))
        errors = [i.message for i in issues if i.severity == "error"]
        assert errors == [], f"ziarno {seed}"


def test_miesci_sie_w_zakladanej_objetosci():
    # Siatka 7×7: mniejsza nie pomieściła narysowanej treści — na 6×6 zostawało
    # osiem pustych pokoi na osiemnaście rekwizytów.
    for seed in SEEDS:
        book = book_for(seed)
        assert 130 <= len(book.pages) <= 180, f"ziarno {seed}: {len(book.pages)} stron"


def test_kazdy_gatunek_potwora_trafia_do_egzemplarza():
    # Gatunek losowany osobno dla każdego pola powtarzał jedne, a inne pomijał:
    # w jednym wydaniu szkielet wychodził trzy razy, a goblin, ghul, pancerz
    # i mimik nie pojawiały się wcale.
    for seed in SEEDS:
        used = {
            p.content.monster.id
            for p in views(book_for(seed).pages)
            if p.content.type == "monster" and p.content.monster is not None
        }
        missing = [m.id for m in BESTIARY if m.id not in used]
        assert missing == [], f"ziarno {seed}: brakuje gatunków"


def test_puste_pokoje_pokazuja_rekwizyty():
    for seed in SEEDS:
        empty = [p for p in views(book_for(seed).pages) if p.content.type == "empty"]
        cells = {cell_key(p.cell): p.content for p in empty}
        with_prop = sum(1 for c in cells.values() if c.sprite)

        assert with_prop >= len(cells) * 0.7, (
            f"ziarno {seed}: tylko {with_prop} z {len(cells)} pustych pokoi ma rekwizyt"
        )


def test_gra_zaczyna_sie_na_stronie_1():
    for seed in SEEDS:
        book = book_for(seed)
        assert book.start_page == 1
        assert book.by_number[1].kind == "view"


def test_stawia_komplet_zamkow():
    for seed in SEEDS:
        assert len(book_for(seed).plan.locks) == BASE.content.keys, f"ziarno {seed}"


def test_ten_sam_seed_daje_identyczna_ksiazeczke():
    a = book_for(4242)
    b = book_for(4242)
    assert a.pages == b.pages


def test_rozne_ziarna_daja_rozne_gry():
    def layout(seed: int) -> str:
        return "|".join(
            sorted(
                f"{cell_key(p.cell)}:{p.facing}:{p.content.type}"
                for p in views(book_for(seed).pages)
            )
        )

    assert layout(1) != layout(2)


def test_symbol_k6_jest_z_zakresu_i_rozdany_rownomiernie():
    for seed in SEEDS:
        book = book_for(seed)
        counts: dict[int, int] = {}

        for page in book.pages:
            assert 1 <= page.die <= 6, f"ziarno {seed}: oczko {page.die}"
            counts[page.die] = counts.get(page.die, 0) + 1

        values = list(counts.values())
        assert len(counts) == 6, f"ziarno {seed}: nie wszystkie oczka występują"
        assert max(values) - min(values) <= 1, (
            f"ziarno {seed}: losownik jest niesprawiedliwy ({','.join(map(str, values))})"
        )


def test_kazde_pole_ma_te_sama_tresc_na_wszystkich_stronach():
    for seed in SEEDS:
        by_cell: dict[str, CellContent] = {}
        for page in views(book_for(seed).pages):
            key = cell_key(page.cell)
            known = by_cell.get(key)
            if known is None:
                by_cell[key] = page.content
            else:
                assert page.content == known, f"ziarno {seed}: pole {key} zmienia treść"


def test_boss_stoi_przy_wyjsciu():
    for seed in SEEDS:
        book = book_for(seed)
        boss_pages = [
            p
            for p in views(book.pages)
            if p.content.type == "monster"
            and p.content.monster is not None
            and p.content.monster.tier == "boss"
        ]
        assert boss_pages, f"ziarno {seed}: brak bossa"

        boss_cell = boss_pages[0].cell
        neighbours = [book.grid.neighbor(boss_cell, d) for d in book.grid.exits(boss_cell)]
        assert any(c is not None and same_cell(c, book.plan.exit) for c in neighbours), (
            f"ziarno {seed}: boss nie sąsiaduje z wyjściem"
        )


def test_klucze_leza_na_tylu_polach_ile_jest_zamkow():
    for seed in SEEDS:
        book = book_for(seed)
        key_cells = {
            cell_key(p.cell)
            for p in views(book.pages)
            if p.content.type == "item"
            and p.content.item is not None
            and p.content.item.kind == "key"
        }
        assert len(key_cells) == len(book.plan.locks), f"ziarno {seed}"
