import importlib.util
from pathlib import Path

import numpy as np
import pytest

spec = importlib.util.spec_from_file_location("value", Path(__file__).parents[1] / "value" / "value.py")
V = importlib.util.module_from_spec(spec)
spec.loader.exec_module(V)


def firm(**k):
    c = dict(revenue_bn=100.0, margin_now=.2, shares_m=1000.0, net_cash_bn=0.0, minority_bn=0.0, tax=.25, discount=.1, recession_sales=0.0,
             recession_margin=0.0, event_sales=-.1, dilution_size=.1, event_chance=.2, dilution_chance=.2, distress_chance=.05,
             y1=(-.05, 0.0, .05), growth=(-.05, 0.0, .05), margin=(.1, .2, .3), sales_to_capital=(1, 2, 3), roic_end=(.1, .2, .3))
    return c | k


def test_no_growth_firm_is_worth_its_profit_over_the_rate():
    v, _ = V.dcf(firm(), V.middle(firm(), g_end=0, issue=0), .1)
    assert v[0] == pytest.approx(15 / .1 * 1.1 ** .5, rel=1e-6)      # £15bn a year after tax, paid mid-year; 1,000m shares


def test_growth_at_the_cost_of_capital_adds_nothing():
    flat = V.dcf(firm(), V.middle(firm(), g_end=0, issue=0), .1)[0][0]
    grows = V.dcf(firm(), V.middle(firm(), y1=0, growth=0, g_end=.03, roic_end=.1, issue=0, sales_to_capital=.1 / .15), .1)[0][0]
    assert grows == pytest.approx(flat, rel=.03)


def test_each_driver_moves_value_the_right_way():
    c = firm(recession_sales=-.2, recession_margin=-.05)
    base = V.dcf(c, V.middle(c), .1)[0][0]
    for worse in (dict(margin=.15), dict(recession=2), dict(event=1), dict(dilution=1), dict(distress=1), dict(issue=.01)):
        assert V.dcf(c, V.middle(c, **worse), .1)[0][0] < base
    assert V.dcf(c, V.middle(c, growth=.05), .1)[0][0] > base
    assert V.dcf(c, V.middle(c), .09)[0][0] > base


def test_draws_stay_in_bounds_and_linked_drivers_move_together():
    c = firm()
    x = V.draw(c, 20000, 1)
    for d in V.DRIVERS:
        assert c[d][0] <= x[d].min() and x[d].max() <= c[d][2]
    assert np.corrcoef(x["growth"], x["margin"])[0, 1] > .25 and np.corrcoef(x["growth"], x["sales_to_capital"])[0, 1] < -.15
    assert np.mean(x["recession"] < 99) == pytest.approx(.5, abs=.02)


def test_reverse_dcf_finds_the_growth_it_was_given():
    c = firm()
    price = V.dcf(c, V.middle(c, growth=.08), .1)[0][0]
    assert V.reverse(c, price)["implied_growth"] == pytest.approx(.08, abs=1e-6)


def test_same_seed_same_answer_and_price_never_sets_value():
    a, b = V.simulate(firm(), 100, 5000), V.simulate(firm(), 300, 5000)
    assert a["median"] == b["median"] and a["p5"] == b["p5"] and a["above"] > b["above"]


def test_real_inputs_follow_the_rules():
    rows = V.read()
    assert len(rows) == 24 and V.G_END[2] < min(c["discount"] for c in rows) and V.G_END[2] < .04
    for c in rows:
        for d in V.DRIVERS:
            V.pert(np.array([.5]), *c[d])
        assert c["basis"] and c["breaks"] and {c["quality"], c["balance"], c["moat"]} <= {"strong", "good", "sound", "mixed", "stretched"}
