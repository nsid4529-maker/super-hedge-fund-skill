import pytest

from paperbet.odds import (LADDER, arb_margin, free_bet_retention, free_bet_snr,
                           hedge, move_ticks, snap_to_tick)


def test_arb_margin_matches_closed_form():
    # profit per £1 = B(1-c)/(L-c) - 1 for a bookmaker back
    for b, l, c in [(3.2, 3.0, 0.05), (2.1, 2.06, 0.02), (3.1, 3.05, 0.05)]:
        assert arb_margin(b, l, c) == pytest.approx(b * (1 - c) / (l - c) - 1)


def test_research_table_values():
    assert arb_margin(3.2, 3.0, 0.05) == pytest.approx(0.0305, abs=1e-4)
    assert arb_margin(3.2, 3.0, 0.02) == pytest.approx(0.0523, abs=1e-4)
    assert arb_margin(2.1, 2.06, 0.05) < 0 < arb_margin(2.1, 2.06, 0.02)


def test_hedge_pays_the_same_either_way():
    h = hedge(25, 4.5, 4.4, 0.02)
    assert h.pnl_if_wins() == pytest.approx(h.pnl_if_loses())


def test_cross_exchange_hedge_equal_with_back_commission():
    h = hedge(10, 3.0, 2.9, 0.02, back_commission=0.05)
    assert h.pnl_if_wins() == pytest.approx(h.pnl_if_loses())


def test_free_bet_example_from_research():
    h = free_bet_snr(10, 6.0, 6.2, 0.02)
    assert h.locked_profit == pytest.approx(7.93, abs=0.01)
    assert h.pnl_if_wins() == pytest.approx(h.pnl_if_loses())
    assert free_bet_snr(10, 6.0, 6.2, 0.05).locked_profit == pytest.approx(7.72, abs=0.01)
    assert 0 < free_bet_retention(6.0, 6.2, 0.02) < 1


def test_free_bet_capital_is_only_liability():
    h = free_bet_snr(10, 5.0, 5.2, 0.02)
    assert h.capital_needed == pytest.approx(h.liability)


def test_ladder_and_ticks():
    assert LADDER[0] == 1.01 and LADDER[-1] == 1000.0
    assert LADDER == sorted(set(LADDER))
    assert move_ticks(2.0, 1) == 2.02
    assert move_ticks(2.0, -1) == 1.99
    assert move_ticks(1.99, 1) == 2.0
    assert move_ticks(6.0, -1) == 5.9
    assert snap_to_tick(3.33) == 3.3
    assert snap_to_tick(3.33, "up") == 3.35
    assert snap_to_tick(0.5) == 1.01
