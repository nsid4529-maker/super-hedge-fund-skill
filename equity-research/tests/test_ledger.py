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
    assert {t.side for t in trades} == {"long"}


def test_warnings():
    t = trade("short", 5)
    a = series(100, 100, 100, 100, 131)
    rows = run([t], a)
    out = " ".join(L.warnings([t], {"AAA": a}, rows))
    assert "Halve or close" in out and "over the limit" in out
    t = trade(weight=80)
    a = series(100, 100, 100, 100, 70)
    assert "Close any shorts" in " ".join(L.warnings([t], {"AAA": a}, run([t], a)))
    a = series(100, 100, 100, 100, 82)
    assert not L.warnings([t := trade(weight=9)], {"AAA": a}, run([t], a))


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


def test_rebalancing_with_no_costs_restores_weights_and_keeps_the_money(monkeypatch):
    for name in ("LONG_TRADE_COST", "SHORT_TRADE_COST", "SHORT_FX_ON_PNL"):
        monkeypatch.setattr(L, name, 0.0)
    monkeypatch.setattr(L, "SHORT_FINANCING", 1e-12)
    a, b = trade(weight=50), trade("short", 20, ticker="BBB")
    prices = {"AAA": series(100, 100, 100, 150, 150), "BBB": series(100, 100, 100, 80, 80), L.WORLD: series(*(100,) * 5)}
    plan = [L.Event(D[0], 100, False), L.Event(D[3], 100, True)]
    rows = L.replay([a, b], prices, series(*(1,) * 5), D, plan=plan)
    assert rows[2]["equity"] == pytest.approx(100 + 25 + 4 + 100)
    assert (rows[2]["long_value"], rows[2]["short_value"]) == pytest.approx((229 * 0.5, 229 * 0.2))
    assert rows[2]["profit_longs"] == pytest.approx(25)
    assert rows[2]["profit_shorts"] == pytest.approx(4)
    assert rows[2]["index"] == pytest.approx(129)
    assert rows[2]["world_tracker"] == pytest.approx(200)
    assert rows[2]["paid_in"] == 200


def test_selling_down_banks_the_gain_and_small_drifts_are_left_alone(monkeypatch):
    monkeypatch.setattr(L, "LONG_TRADE_COST", 0.0)
    t = trade(weight=50)
    rows = run_plan(t, (100, 100, 200, 200, 200))
    assert t.units < 0.5
    assert rows[-1]["profit_longs"] == pytest.approx(50)
    t = trade(weight=50)
    run_plan(t, (100, 100, 104, 104, 104))
    assert t.units == pytest.approx(0.5)


def run_plan(t, closes):
    plan = [L.Event(D[0], 100, False), L.Event(D[2], 0, True)]
    return L.replay([t], {"AAA": series(*closes), L.WORLD: series(*(100,) * 5)}, series(*(1,) * 5), D, plan=plan)


def test_paying_money_in_is_not_counted_as_profit():
    plan = [L.Event(D[0], 100, False), L.Event(D[2], 500, False)]
    rows = L.replay([trade()], {"AAA": series(*(100,) * 5), L.WORLD: series(*(100,) * 5)}, series(*(1,) * 5), D, plan=plan)
    assert rows[-1]["equity"] == pytest.approx(600 - 10 * L.LONG_TRADE_COST)
    assert rows[-1]["index"] == pytest.approx(rows[0]["index"])


def test_the_real_plan_loads():
    plan = L.read_plan(Path(__file__).parents[1] / "plan.csv")
    assert [e.paid_in for e in plan if e.paid_in] == [500, 500]


def test_indexes_get_the_same_money_and_only_foreign_ones_carry_the_currency():
    prices = {"AAA": series(*(100,) * 5), L.WORLD: series(*(100,) * 5), "SPY": series(100, 100, 120, 120, 120),
              "ISF.L": series(900, 900, 900, 990, 990, div={D[2]: 9})}
    plan = [L.Event(D[0], 100, False), L.Event(D[4], 100, False)]
    rows = L.replay([trade()], prices, series(1, 1, 1.25, 1.25, 1.25), D, plan=plan)
    assert rows[2]["sp500"] == pytest.approx(100 * 1.2 / 1.25)
    assert rows[2]["ftse100"] == pytest.approx(111)
    assert rows[3]["ftse100"] == pytest.approx(211)


def test_a_full_book_can_rebalance_after_its_cover_pays_out():
    H = L.H
    crash = series(100, 100, 100, 55, 55)
    put = H.Hedge("p", "put", "SPY", "IV", 25, 0.9, date(2027, 6, 17), D[0])
    trades = [trade(weight=68), trade(weight=31, ticker=L.WORLD)]
    plan = [L.Event(D[0], 100, False), L.Event(D[3], 0, True)]
    rows = L.replay(trades, {"AAA": crash, L.WORLD: crash, "SPY": crash}, series(*(1,) * 5), D, [put], {"IV": {D[0]: 0.18}}, plan)
    assert rows[2]["profit_hedges"] > 5
    assert sum(t.value(55, 1) for t in trades) <= rows[-1]["equity"]      # never spends more than it has
    assert put.units * 55 == pytest.approx(rows[2]["equity"] * 0.25, rel=0.02)


def test_size_limits_skip_the_tracker_but_keep_some_cash():
    L.check([trade(weight=10), trade(weight=31, ticker=L.WORLD)])
    with pytest.raises(ValueError):
        L.check([trade(weight=10), trade(weight=90, ticker=L.WORLD)])
