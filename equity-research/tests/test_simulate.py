import sys
from pathlib import Path

import pytest

np = pytest.importorskip("numpy")
sys.path.insert(0, str(Path(__file__).parents[1]))
import ledger as L
import simulate as S


def test_average_return_matches_the_assumption():
    rng = np.random.default_rng(0)
    r = rng.normal(0, 0.01, (2000, 2))
    r -= r.mean(axis=0)
    g = S.paths(r, np.array([0.08, -0.10]), 20000, rng)
    assert g[:, -1].mean(axis=0) == pytest.approx([1.08, 0.90], abs=0.006)


def test_flat_market_leaves_only_costs():
    g = np.ones((1, S.DAYS, 2))
    v = S.fund_value(g, np.array([75.0, -20.0]), np.ones((1, S.DAYS)))
    cost = 75 * L.LONG_TRADE_COST * 2 + 20 * L.SHORT_TRADE_COST * 2 + 20 * L.SHORT_FINANCING
    assert v[0, -1] == pytest.approx(100 - cost)


def test_short_loses_when_price_rises_and_currency_moves_longs_only():
    g = np.ones((1, S.DAYS, 2))
    base = S.fund_value(g, np.array([50.0, -10.0]), np.ones((1, S.DAYS)))[0, -1]
    up = g.copy()
    up[:, :, 1] = 1.5
    assert S.fund_value(up, np.array([50.0, -10.0]), np.ones((1, S.DAYS)))[0, -1] == pytest.approx(base - 5 * (1 + L.SHORT_FX_ON_PNL))
    assert S.fund_value(g, np.array([50.0, -10.0]), np.full((1, S.DAYS), 0.9))[0, -1] == pytest.approx(base - 5)
