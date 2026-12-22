import sys
from datetime import date, timedelta
from math import exp
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1]))
import hedges as H
import ledger as L

D = [date(2027, 1, 4) + timedelta(days=i) for i in range(5)]
FX = L.Series({d: 1.25 for d in D})


def book(kind, **kw):
    base = dict(id="h", kind=kind, underlying="SPY" if kind == "put" else "CDX", volatility="IV" if kind == "put" else "",
                size_pct=50, strike_pct=0.9, expiry=date(2027, 6, 17) if kind == "put" else date(2031, 12, 20), decided=D[0])
    return H.Hedge(**base | kw)


def run(h, spy=(100,) * 5, marks=None):
    prices = {L.WORLD: L.Series(dict(zip(D, (100,) * 5))), "AAA": L.Series(dict(zip(D, (100,) * 5))), "SPY": L.Series(dict(zip(D, spy)))}
    trade = L.Trade("AAA", "AAA", "long", 10, D[0])
    return L.replay([trade], prices, FX, D, [h], marks or {"IV": {D[0]: 0.2}, "CDX": {D[0]: 0.006}})


def test_put_matches_a_textbook_value_and_parity(monkeypatch):
    monkeypatch.setattr(H, "RATE", 0.05)
    monkeypatch.setattr(H, "DIVIDEND_YIELD", 0.0)
    assert H.put(100, 100, 1, 0.2) == pytest.approx(5.5735, abs=1e-4)
    assert H.put(1e-9, 100, 1, 0.2) == pytest.approx(100 * exp(-0.05), abs=1e-6)
    assert H.put(80, 100, 0, 0.2) == 20


def test_buying_a_put_costs_only_the_dealing_charge_that_day():
    h = book("put")
    rows = run(h)
    premium = h.entry_value
    assert h.strike == 90 and h.entry_date == D[1]
    assert rows[0]["profit_hedges"] == pytest.approx(-premium * H.PUT_COST)
    assert rows[0]["equity"] == pytest.approx(100 - 10 * L.LONG_TRADE_COST - premium * H.PUT_COST)


def test_put_gains_in_a_crash_and_loses_at_most_its_premium():
    h = book("put")
    assert run(h, (100, 100, 60, 60, 60))[-1]["profit_hedges"] > 13        # £50 covered, 30 points below the strike
    h = book("put")
    assert run(h, (100, 100, 300, 300, 300))[-1]["profit_hedges"] == pytest.approx(-h.entry_value * (1 + H.PUT_COST), abs=0.01)


def test_cds_pays_its_yearly_charge_and_gains_when_spreads_widen():
    h = book("cds")
    flat = run(h)
    day = 50 * (0.006 + H.ROLL * H.annuity(0.006, 4.95)) / 365      # the charge, plus the slow loss from ageing
    assert flat[1]["profit_hedges"] - flat[0]["profit_hedges"] == pytest.approx(-day, abs=1e-4)
    wide = run(book("cds"), marks={"CDX": {D[0]: 0.006, D[2]: 0.015}})[1]["profit_hedges"]
    assert wide == pytest.approx(50 * 0.009 * H.annuity(0.015, 4.95) - 50 * H.CDS_COST * H.annuity(0.006, 4.95), abs=0.01)


def test_closing_a_hedge_turns_its_value_into_cash():
    h = book("put", exit_decided=D[2])
    rows = run(h, (100, 100, 60, 60, 60))
    assert h.exit_date == D[3]
    assert rows[-1]["profit_hedges"] == pytest.approx(h.flows) == pytest.approx(rows[2]["profit_hedges"])
    assert rows[-1]["equity"] == pytest.approx(100 - 10 * L.LONG_TRADE_COST + h.flows)


def test_old_marks_and_short_dated_puts_raise_alerts():
    h = book("put")
    run(h)
    marks = {"IV": {D[0]: 0.2}}
    assert H.alerts([h], marks, D[4]) == []
    assert len(H.alerts([h], marks, date(2027, 4, 1))) == 2


def test_the_real_files_load():
    here = Path(__file__).parents[1]
    marks = H.read_marks(here / "marks.csv")
    for h in H.read_hedges(here / "hedges.csv"):
        assert H.latest(marks[h.volatility or h.underlying], h.decided)[1] < 1


def test_resizing_cover_at_the_same_price_costs_only_dealing(monkeypatch):
    monkeypatch.setattr(H, "PUT_COST", 0.0)
    monkeypatch.setattr(H, "CDS_COST", 0.0)
    monkeypatch.setattr(H, "ROLL", 0.0)
    for kind in ("put", "cds"):
        h = book(kind)
        run(h)
        prices, marks = {"SPY": L.Series(dict(zip(D, (100,) * 5)))}, {"IV": {D[0]: 0.2}, "CDX": {D[0]: 0.009}}
        for equity in (200, 50):
            before = h.flows + H.value(h, D[4], prices, marks) / 1.25
            H.resize(h, D[4], equity, prices, marks, 1.25, 0.05)
            assert h.flows + H.value(h, D[4], prices, marks) / 1.25 == pytest.approx(before)
            assert h.units == pytest.approx(equity * 0.5 * 1.25 / (100 if kind == "put" else 1))
