import math

import pytest

from paperbet import quant as q
from paperbet.odds import LADDER


def shin_prices(p, z):
    """Shin's model forward: the prices a bookmaker sets for true p and insider share z."""
    s = [math.sqrt(z * x + (1 - z) * x * x) for x in p]
    return [1 / (x * sum(s)) for x in s]


def test_shin_recovers_the_true_probabilities():
    p = [0.6, 0.25, 0.15]
    for z in (0.01, 0.03, 0.08):
        assert q.fair_probs(shin_prices(p, z), "shin") == pytest.approx(p, abs=1e-9)


def test_overround_methods_sum_to_one_and_shade_longshots_differently():
    odds = [1.5, 4.2, 7.0]
    assert q.overround(odds) == pytest.approx(0.0476, abs=1e-4)
    mult, power, shin = (q.fair_probs(odds, m) for m in ("multiplicative", "power", "shin"))
    for p in (mult, power, shin):
        assert sum(p) == pytest.approx(1)
    # Taking the margin out evenly leaves the longshot too likely; power and Shin take more from it.
    assert power[2] < mult[2] and shin[2] < mult[2]
    assert power[0] > mult[0] and shin[0] > mult[0]


def test_expected_values():
    assert q.back_ev(0.5, 2.0) == pytest.approx(0)
    assert q.back_ev(0.5, 2.0, 0.05) == pytest.approx(-0.025)
    assert q.lay_ev(0.5, 2.0, 0.05) == pytest.approx(-0.025)
    assert q.clv(2.1, 0.5) == pytest.approx(0.05)


def test_kelly():
    assert q.kelly(0.55, 2.0) == pytest.approx(0.10)
    assert q.kelly(0.45, 2.0) == 0
    f = q.kelly(0.55, 2.0)
    # Growth peaks at Kelly and is about zero at twice Kelly.
    assert q.kelly_growth(f, 0.55, 2.0) > q.kelly_growth(f / 2, 0.55, 2.0) > 0
    assert q.kelly_growth(2 * f, 0.55, 2.0) == pytest.approx(0, abs=2e-3)


def test_gamblers_ruin():
    assert q.ruin_probability(10, 20, 0.5) == pytest.approx(0.5)
    assert q.ruin_probability(10, 20, 0.48) == pytest.approx(0.6901, abs=1e-4)


def test_bankroll_simulation_overbetting_hurts():
    half = q.simulate_bankroll(0.55, 2.0, 0.05, 300, runs=500)
    triple = q.simulate_bankroll(0.55, 2.0, 0.30, 300, runs=500)
    assert triple["prob_ruin"] > half["prob_ruin"]
    assert triple["median_final"] < half["median_final"]


def test_luck_checks():
    assert q.prob_false_win(20) == pytest.approx(0.6415, abs=1e-4)
    assert q.expected_max_sharpe(50, 0.5) == pytest.approx(1.1382, abs=1e-4)
    assert q.bets_needed(0.02, 1.0) == 9604
    xs = [1.0, -1.0] * 50 + [1.0] * 10
    assert q.t_stat(xs) > 0 and 0.5 < q.psr(xs) < 1
    assert q.dsr(xs, 20) < q.psr(xs)


def test_drawdown_and_var():
    assert q.drawdown([100, 110, 55, 60, 120]) == (pytest.approx(-0.5), 2)
    var, es = q.var_es([-10] * 5 + [1] * 95)
    assert var == 10 and es == 10


def test_microstructure():
    assert q.spread_ticks(2.0, 2.04, LADDER) == 2
    assert q.weighted_mid_prob(2.0, 2.02, 100, 100) == pytest.approx((0.5 + 1 / 2.02) / 2)


def test_arb_ev_counts_stale_prices_and_voids():
    ev, sd = q.arb_ev(0.02, 50, 0.0, 0.0, 49, 2.0, 0.5, 0.05)
    assert ev == pytest.approx(1.0) and sd == pytest.approx(0)
    ev, sd = q.arb_ev(0.02, 50, 0.6, 0.02, 49, 2.0, 0.5, 0.05)
    # 0.392 * £1 + 0.004 * £46.55 - 0.004 * £49: a 2% arb keeps well under half its value.
    assert ev == pytest.approx(0.3822) and sd == pytest.approx(4.3032, abs=1e-4)
