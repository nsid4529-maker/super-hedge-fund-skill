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
