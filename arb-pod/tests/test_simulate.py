import pytest

import arb
import simulate as sim

DEAL = dict(day=0, days=100, gap=0.10, fall=0.3, risk="new", main=True, value=1e7,
            failed=False, raised=False, end=1.0)


def test_no_deals_is_just_cash():
    r = sim.year([])
    assert r["value"] == pytest.approx(104) and r["gain"] == pytest.approx(0)


def test_one_completed_deal():
    cost = 100 * 1.001 * 1.005
    left = 365 - 114
    want = 90 * 1.04 + 10 / cost * 110 * 1.04 ** (left / 365)
    assert sim.year([DEAL])["value"] == pytest.approx(want)


def test_one_collapsed_deal():
    cost = 100 * 1.001 * 1.005
    want = 90 * 1.04 + 10 / cost * 70 * 0.999 * 1.04 ** ((365 - 50) / 365)
    assert sim.year([{**DEAL, "failed": True, "end": 0.5}])["value"] == pytest.approx(want)


def test_monthly_deposits_go_to_both_sides():
    r = sim.year([], monthly=100)
    assert 1200 < r["bench"] < 1248 and r["gain"] == pytest.approx(0)


def test_collapse_rate_matches_the_input_when_my_estimates_are_right():
    import random
    d = [x for i in range(600) for x in sim.make_deals(random.Random(i), 0.0)]
    want = sim.CONTESTED * arb.FAIL["contested"] + (1 - sim.CONTESTED) * arb.FAIL["new"]
    assert sum(x["failed"] for x in d) / len(d) == pytest.approx(want, abs=0.006)
