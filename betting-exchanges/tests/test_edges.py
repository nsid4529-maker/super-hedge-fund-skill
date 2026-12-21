from datetime import date

import pytest

from paperbet import edges


def match(ftr, bfec, b365c=None, ht=(0, 0), div="E0"):
    r = {"FTR": ftr, "_div": div, "_date": date(2025, 9, 1), "HTHG": str(ht[0]), "HTAG": str(ht[1])}
    r.update({f"BFEC{o}": str(x) for o, x in zip("HDA", bfec)})
    if b365c:
        r.update({f"B365C{o}": str(x) for o, x in zip("HDA", b365c)})
    return r


def test_season_label():
    assert edges.season({"_date": date(2025, 8, 9)}) == "2526"
    assert edges.season({"_date": date(2026, 5, 1)}) == "2526"


def test_favourite_and_longshot_rules():
    r = match("H", (1.3, 5.5, 12.0))
    assert edges.b1_favourites(r) == [pytest.approx(0.3 * 0.98)]
    # The 12.0 shot (about 7%) is laid at 12.5 (one tick up) and loses, so the layer keeps 98p.
    assert edges.b2_lay_longshots(r) == [pytest.approx(0.98)]


def test_two_up_pays_out_when_two_ahead_at_half_time():
    hedged_loss = edges.b14_two_up(match("D", (1.5, 4.5, 7.0), (1.45, 4.3, 6.5), ht=(0, 0)))[0]
    triggered = edges.b14_two_up(match("D", (1.5, 4.5, 7.0), (1.45, 4.3, 6.5), ht=(2, 0)))[0]
    assert hedged_loss < 0
    assert triggered == pytest.approx(hedged_loss + 1.45)   # back pays as a winner: +0.45 instead of -1
    assert edges.b14_two_up(match("D", (1.5, 4.5, 7.0), (1.45, 4.3, 6.5), div="E1")) == []
