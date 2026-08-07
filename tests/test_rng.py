from __future__ import annotations

import pytest

from labirynt.rng import create_rng


def test_to_samo_ziarno_daje_ten_sam_ciag():
    a = [create_rng(123).next() for _ in range(50)]
    b = [create_rng(123).next() for _ in range(50)]
    assert a == b


def test_rozne_ziarna_daja_rozne_ciagi():
    a = create_rng(1)
    b = create_rng(2)
    left = [a.next() for _ in range(20)]
    right = [b.next() for _ in range(20)]
    assert left != right


def test_next_miesci_sie_w_zakresie():
    rng = create_rng(7)
    for _ in range(10_000):
        value = rng.next()
        assert 0 <= value < 1, f"poza zakresem: {value}"


def test_int_nigdy_nie_zwraca_max():
    rng = create_rng(9)
    for _ in range(10_000):
        value = rng.int(6)
        assert isinstance(value, int) and 0 <= value < 6


def test_range_obejmuje_oba_konce():
    rng = create_rng(11)
    seen = {rng.range(2, 5) for _ in range(5_000)}
    assert sorted(seen) == [2, 3, 4, 5]


def test_shuffle_zachowuje_elementy_i_nie_rusza_oryginalu():
    rng = create_rng(13)
    original = [1, 2, 3, 4, 5, 6, 7, 8]
    shuffled = rng.shuffle(original)
    assert sorted(shuffled) == original
    assert original == [1, 2, 3, 4, 5, 6, 7, 8]


def test_pick_na_pustej_liscie_rzuca():
    with pytest.raises(ValueError, match="pusta tablica"):
        create_rng(1).pick([])


def test_chance_zero_nigdy_jeden_zawsze():
    rng = create_rng(17)
    for _ in range(200):
        assert rng.chance(0) is False
        assert rng.chance(1) is True
