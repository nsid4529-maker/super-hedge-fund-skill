import glob
from pathlib import Path

import pytest

from paperbet import mb_compare as m

FILES = sorted(glob.glob(str(Path(__file__).resolve().parent.parent / "data" / "E0_2425.csv")))


@pytest.mark.skipif(not FILES, reason="football-data CSVs not downloaded")
def test_runs_are_repeatable_and_profitable():
    a, _ = m.run(FILES, runs=3, horizon=56, strategies=m.STRATEGIES[:2])
    b, _ = m.run(FILES, runs=3, horizon=56, strategies=m.STRATEGIES[:2])
    assert [r.profit for r in a["baseline"]] == [r.profit for r in b["baseline"]]
    rows = m.summarise(a)
    base = next(r for r in rows if r["strategy"] == "baseline")
    assert base["vs_baseline"] == 0 and base["median"] > 0
    # qualifying bets cost money, free bets make it
    assert all(r.qualifying_loss <= 0 < r.free_bet_profit for r in a["baseline"])


def test_smarkets_lays_are_cheaper():
    from paperbet.odds import free_bet_snr
    assert free_bet_snr(10, 5.0, 5.2, 0.02).locked_profit > free_bet_snr(10, 5.0, 5.2, 0.05).locked_profit



def test_slippage_is_drawn_once_after_the_pick():
    """One slip draw, for the chosen match only. Drawing per candidate before
    choosing lets the pick dodge slippage by favouring ones that didn't slip."""
    import random
    from datetime import date
    from paperbet.odds import move_ticks

    class Rng(random.Random):
        calls = 0

        def random(self):
            Rng.calls += 1
            return 0.0                      # always below slip_prob: slips

    sim = m.Sim(m.STRATEGIES[0], m.World(slip_prob=0.5), {}, date(2025, 1, 1), 7, 100.0, Rng(0))
    Rng.calls = 0
    events = [([2.5, 3.4, 3.0], {"B365C": [2.6, 3.5, 3.1]}),
              ([2.2, 3.4, 3.4], {"B365C": [2.3, 3.5, 3.5]})]
    _, back, lay, _ = sim._pick(events, "B365C", (2.0, 5.0),
                                lambda b, l, c: m.hedge(1, b, l, c).locked_profit)
    assert Rng.calls == 1
    quoted = {2.6: 2.5, 3.5: 3.4, 3.1: 3.0, 2.3: 2.2}[back]
    assert lay == move_ticks(move_ticks(quoted, 1), 1)
