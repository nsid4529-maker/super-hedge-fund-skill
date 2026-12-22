import sys
from datetime import date
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1]))
import arb

T = date(2027, 1, 22)


def deal(**k):
    base = dict(ticker="AAA", target="A", offer_p=110, all_cash=True, recommended=True, main_market=True,
                risk="routine", done_by=date(2027, 3, 31), undisturbed_p=80, checked=T)
    return arb.Deal(**{**base, **k})


def test_costs_and_edge():
    e = arb.evaluate(deal(), 100, 1e7, T)
    assert e["cost_p"] == pytest.approx(100 * 1.001 * 1.005)
    assert e["edge"] == pytest.approx(0.96 * e["gain"] - 0.04 * e["loss"] - e["cash"])
    assert e["reject"] == ""


def test_breakeven_failure_gives_exactly_the_cash_return():
    e = arb.evaluate(deal(), 100, 1e7, T)
    p = e["breakeven_fail"]
    assert (1 - p) * e["gain"] - p * e["loss"] == pytest.approx(e["cash"])


def test_only_a_new_offer_that_is_not_final_can_be_raised():
    new = arb.evaluate(deal(risk="new"), 100, 1e7, T)
    final = arb.evaluate(deal(risk="new", final=True), 100, 1e7, T)
    assert new["edge"] - final["edge"] == pytest.approx(0.09 * 0.05 * 110 / new["cost_p"])
    assert new["fail"] == final["fail"] == 0.07


def test_aim_pays_no_stamp_duty():
    assert arb.evaluate(deal(main_market=False), 100, 1e7, T)["cost_p"] == pytest.approx(100.1)


@pytest.mark.parametrize("change,why", [
    (dict(all_cash=False), "not all cash"), (dict(recommended=False), "not recommended"),
    (dict(checked=date(2027, 1, 1)), "stale"), (dict(done_by=date(2027, 1, 20)), "past"),
    (dict(offer_p=101), "too small"), (dict(undisturbed_p=None), "no pre-bid")])
def test_rejections(change, why):
    assert why in arb.evaluate(deal(**change), 100, 1e7, T)["reject"]


def test_ledger_buys_once_and_settles_with_interest():
    s = arb.new_state()
    arb.accrue(s, T)
    e = arb.evaluate(deal(), 100, 1e7, T)
    assert arb.buy(s, [e], {"AAA": 100}, T) == ["AAA"]
    assert s["cash"] == pytest.approx(90)
    assert arb.buy(s, [e], {"AAA": 100}, T) == []
    end = date(2027, 4, 1)
    arb.accrue(s, end)
    arb.settle(s, [dict(ticker="AAA", date="2027-04-01", price_p="110", result="completed")], end)
    r = (1.04) ** ((end - T).days / 365)
    assert s["cash"] == pytest.approx(90 * r + 10 * (1 + e["gain"]))
    assert s["open"] == {} and s["closed"][0]["pnl"] == pytest.approx(10 * e["gain"])


def test_skipped_deals_are_followed_to_the_end():
    s = arb.new_state()
    e = arb.evaluate(deal(offer_p=101), 100, 1e7, T)
    arb.track_skipped(s, [e], [], T)
    arb.track_skipped(s, [e], [], date(2027, 1, 29))
    assert s["skipped"]["AAA"]["seen"] == "2027-01-22"
    end = dict(ticker="AAA", date="2027-04-01", price_p="101", result="completed")
    arb.track_skipped(s, [], [end], date(2027, 4, 2))
    assert s["skipped"] == {} and s["skipped_done"][0]["return"] == pytest.approx(e["gain"])


def test_position_cap():
    s = arb.new_state()
    arb.accrue(s, T)
    es = [arb.evaluate(deal(ticker=f"T{i}"), 100, 1e7, T) for i in range(15)]
    arb.buy(s, es, {}, T)
    assert len(s["open"]) == 10 and s["cash"] >= -1e-9


def test_cannot_run_backwards():
    s = arb.new_state()
    arb.accrue(s, T)
    with pytest.raises(ValueError):
        arb.accrue(s, date(2027, 1, 1))
