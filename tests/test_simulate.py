"""
Testy rozgrywki, nie struktury. Walidator odpowiada na pytanie "czy da się
przejść"; te testy odpowiadają na "czy da się przejść *grając*" — i pilnują
dwóch livelocków, które faktycznie wystąpiły podczas budowy:

 1. ucieczka od potwora → powrót po niezbadane pole → znowu ucieczka,
 2. ołtarz przy pełnym HP i handlarz bez monet zostawały wiecznym celem.

Oba objawiały się wyłącznie jako 86% przejść kończących się limitem ruchów —
żaden test strukturalny ich nie widział.
"""

from __future__ import annotations

from dataclasses import replace

from labirynt.book.balance import BalanceTarget, tune_start_hp
from labirynt.book.book import PlayerConfig, ViewPage, build_book
from labirynt.book.simulate import FLEE_COST, simulate, simulate_run
from labirynt.pipeline.load_config import load_config
from labirynt.rng import create_rng

from conftest import BASE, book_for

SEEDS = [1, 2, 3, 7, 42, 777, 20260806, 99999]


# --- symulacja rozgrywki ----------------------------------------------- #


def test_zadne_przejscie_nie_utyka():
    for seed in SEEDS:
        stats = simulate(book_for(seed), 400, seed + 1)
        assert stats.stuck == 0, (
            f"ziarno {seed}: {stats.stuck} przejść utknęło "
            f"({'; '.join(stats.stuck_reasons)})"
        )


def test_gra_jest_do_przejscia_i_nie_jest_spacerem():
    for seed in SEEDS:
        stats = simulate(book_for(seed), 400, seed + 1)
        assert stats.wins > 0, f"ziarno {seed}: nigdy nie da się wygrać"
        assert stats.deaths > 0, f"ziarno {seed}: nigdy nie da się zginąć"
        assert 0.4 < stats.win_rate < 0.95, (
            f"ziarno {seed}: skuteczność {stats.win_rate * 100:.1f}% poza rozsądnym zakresem"
        )


def test_wygrana_wymaga_zebrania_wszystkich_kluczy():
    for seed in SEEDS:
        book = book_for(seed)
        rng = create_rng(seed + 1)

        for _ in range(200):
            result = simulate_run(book, rng)
            if result.outcome != "win":
                continue
            assert result.keys_found == len(book.plan.locks), (
                f"ziarno {seed}: wygrana bez kompletu kluczy — drzwi czegoś nie blokują"
            )


def test_rozgrywka_trwa_sensownie_dlugo():
    for seed in SEEDS:
        stats = simulate(book_for(seed), 300, seed + 1)
        assert 25 <= stats.median_turns <= 400, (
            f"ziarno {seed}: mediana {stats.median_turns} przewróconych stron"
        )


def test_gracz_nigdy_nie_konczy_z_ujemnym_hp_ani_monetami():
    book = book_for(BASE.seed)
    rng = create_rng(5)
    for _ in range(500):
        result = simulate_run(book, rng)
        assert result.coins >= 0, "ujemne monety"
        if result.outcome == "win":
            assert result.hp > 0, "wygrana z zerowym HP"


def test_zapis_przebiegu_konczy_sie_tym_co_mowi_wynik():
    book = book_for(BASE.seed)
    rng = create_rng(3)
    for _ in range(100):
        trace: list[str] = []
        result = simulate_run(book, rng, trace)
        if result.outcome == "win":
            assert "WYJŚCIE" in trace[-1]
        if result.outcome == "death":
            assert "ŚMIERĆ" in trace[-1]


# --- mechanika walki --------------------------------------------------- #


def test_ucieczka_kosztuje_stale_hp():
    assert isinstance(FLEE_COST, int) and FLEE_COST > 0


def test_gracze_uciekaja():
    total = sum(simulate(book_for(seed), 300, seed + 1).avg_fled for seed in SEEDS)
    assert total > 0, "nikt nigdy nie ucieka — zasada jest zbędna albo nieosiągalna"


def test_kazda_rozgrywka_zawiera_walki():
    for seed in SEEDS:
        stats = simulate(book_for(seed), 300, seed + 1)
        assert stats.avg_fights >= 2, f"ziarno {seed}: średnio {stats.avg_fights} walk"


# --- auto-strojenie trudności ------------------------------------------ #


def test_dobiera_hp_tak_zeby_kazde_ziarno_trafilo_w_cel():
    # Mały budżet przejść — test ma pilnować kierunku, nie mierzyć dokładnie.
    target = BalanceTarget(win_rate=0.72, tolerance=0.09, runs=300, min_hp=8, max_hp=20)

    for seed in [3, 42, 777]:
        result = tune_start_hp(replace(BASE, seed=seed), target)
        assert result.within_tolerance, (
            f"ziarno {seed}: przy {result.start_hp} HP skuteczność "
            f"{result.win_rate * 100:.1f}%, cel {target.win_rate * 100}%"
        )


def test_wiecej_hp_nigdy_nie_pogarsza_szans():
    seed = 42

    def rate(hp: int) -> float:
        config = replace(
            BASE, seed=seed, player=PlayerConfig(start_hp=hp, max_hp=hp, start_coins=0)
        )
        return simulate(build_book(config), 600, seed + 1).win_rate

    assert rate(16) >= rate(9), "przy 16 HP gra się trudniej niż przy 9 — coś jest odwrócone"


# --- konfiguracja startowa --------------------------------------------- #


def test_domyslne_hp_trafia_w_docelowa_trudnosc():
    config = load_config()
    stats = simulate(build_book(config), 1000, config.seed + 1)

    assert 0.6 < stats.win_rate < 0.85, (
        f"skuteczność {stats.win_rate * 100:.1f}% — przestrój config przez labirynt-balance"
    )


def test_start_hp_miesci_sie_w_limicie():
    # Strojenie dopuszcza start o punkt poniżej limitu jako pół stopnia trudności,
    # ale większa różnica oznaczałaby, że gracz zaczyna bez wyraźnego powodu ranny.
    player = load_config().player

    assert player.start_hp <= player.max_hp, "start powyżej limitu"
    assert player.start_hp >= player.max_hp - 1, (
        f"start {player.start_hp} przy limicie {player.max_hp} — za duża różnica"
    )


# --- spójność stron gry ------------------------------------------------ #


def test_kazda_strona_z_potworem_pokazuje_komplet_danych():
    for seed in SEEDS:
        pages = [
            p
            for p in book_for(seed).pages
            if isinstance(p, ViewPage) and p.content.type == "monster"
        ]

        for page in pages:
            monster = page.content.monster
            assert monster is not None, "brak potwora"
            assert monster.hearts > 0, f"{monster.name}: zero serc do odhaczenia"
            assert len(monster.strip) == 6, f"{monster.name}: pasek k6 niepełny"
            assert len(monster.flavor) > 0, f"{monster.name}: brak opisu"
