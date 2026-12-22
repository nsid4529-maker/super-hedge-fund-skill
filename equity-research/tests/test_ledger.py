import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1]))
import ledger as L

D = [date(2027, 1, 4) + timedelta(days=i) for i in range(5)]  # Mon to Fri


def series(*closes, div=None):
    return L.Series(dict(zip(D, closes)), div or {})


def trade(side="long", weight=10, decided=D[0], out=None, ticker="AAA"):
    return L.Trade(ticker, ticker, side, weight, decided, out)


def run(trades, a, fx=(1, 1, 1, 1, 1), world=(100,) * 5):
    return L.replay(trades, {"AAA": a, L.WORLD: series(*world)}, series(*fx), D)


def test_fills_at_the_first_close_after_the_decision():
    t = trade()
    rows = run([t], series(100, 110, 121, 121, 121))
    assert (t.entry_date, t.entry_price) == (D[1], 110)
    assert rows[0]["date"] == D[1].isoformat()
    cost = 10 * L.LONG_TRADE_COST
    assert rows[0]["equity"] == pytest.approx(100 - cost)
    assert rows[1]["equity"] == pytest.approx(101 - cost)


def test_long_carries_the_currency_and_short_principal_does_not():
    flat = series(100, 100, 100, 100, 100)
    fx = (1, 1, 1.25, 1.25, 1.25)       # the pound rises 25%
    long = run([trade()], flat, fx)[1]["equity"]
    short = run([trade("short", 5)], flat, fx)[1]
    assert long == pytest.approx(98 - 10 * L.LONG_TRADE_COST)
    assert short["equity"] + short["short_financing_paid"] == pytest.approx(100 - 5 * L.SHORT_TRADE_COST)


def test_short_gains_when_price_falls_and_pays_financing():
    rows = run([trade("short", 5)], series(100, 100, 80, 80, 80))
    charge = 4 * L.SHORT_FINANCING / 365
    assert rows[1]["equity"] == pytest.approx(100 + 1 - 5 * L.SHORT_TRADE_COST - charge)
    assert rows[1]["short_financing_paid"] == pytest.approx(charge)
    assert rows[1]["equity_at_low_financing"] > rows[1]["equity"]


def test_dividends_are_taxed_on_longs_and_owed_in_full_on_shorts():
    a = series(100, 100, 100, 100, 100, div={D[1]: 9, D[2]: 2})    # the first is on the fill day, so not ours
    long = run([trade()], a)[-1]["equity"]
    s = run([trade("short", 5)], a)[-1]
    assert long == pytest.approx(100 - 10 * L.LONG_TRADE_COST + 0.2 * 0.85)
    assert s["equity"] + s["short_financing_paid"] == pytest.approx(100 - 5 * L.SHORT_TRADE_COST - 0.1)


@pytest.mark.parametrize("side", ["long", "short"])
def test_profit_by_side_adds_up_to_equity_after_an_exit(side):
    t = trade(side, 5, out=D[2])
    rows = run([t], series(100, 100, 110, 120, 300))
    assert t.exit_date == D[3]
    assert rows[-1]["equity"] == pytest.approx(rows[-2]["equity"])       # nothing moves once closed
    assert rows[-1]["open_exposure"] == 0
    for r in rows:
        assert r["equity"] == pytest.approx(100 + r["profit_longs"] + r["profit_shorts"])


def test_missing_price_on_fill_day_waits():
    t = trade()
    a = L.Series({D[0]: 100, D[2]: 105, D[3]: 105, D[4]: 105})
    run([t], a)
    assert t.entry_date == D[2]


def test_size_limits():
    L.check([trade(weight=10)])
    for bad in ([trade(weight=11)], [trade("short", 7)], [trade(), trade()],
                [trade(weight=9, ticker=str(i)) for i in range(9)]):
        with pytest.raises(ValueError):
            L.check(bad)


def test_the_real_portfolio_is_within_limits():
    trades = L.read_trades(L.HERE / "portfolio.csv")
    assert {t.side for t in trades} == {"long", "short"}


def test_warnings():
    t = trade("short", 5)
    a = series(100, 100, 100, 100, 131)
    rows = run([t], a)
    out = " ".join(L.warnings([t], {"AAA": a}, rows))
    assert "Halve or close" in out and "over the limit" in out
    t = trade(weight=80)
    a = series(100, 100, 100, 100, 70)
    assert "Close the shorts" in " ".join(L.warnings([t], {"AAA": a}, run([t], a)))


def test_todays_bar_is_ignored_until_the_close():
    ts = [int(datetime(2027, 1, d, 14, 30, tzinfo=timezone.utc).timestamp()) for d in (4, 5)]
    data = {"chart": {"result": [{"meta": {"gmtoffset": -18000}, "timestamp": ts,
                                  "indicators": {"quote": [{"close": [1.0, 2.0]}]}}]}}
    assert len(L.parse(data, datetime(2027, 1, 5, 20, 0, tzinfo=timezone.utc)).close) == 1
    assert len(L.parse(data, datetime(2027, 1, 5, 21, 30, tzinfo=timezone.utc)).close) == 2


def test_changed_history_is_reported(tmp_path):
    p = tmp_path / "returns.csv"
    p.write_text("date,equity\n2027-01-04,100\n2027-01-05,101\n")
    out = L.changed_history(p, [{"date": "2027-01-04", "equity": 100.0}, {"date": "2027-01-05", "equity": 99.0}])
    assert len(out) == 1 and "2027-01-05" in out[0]
