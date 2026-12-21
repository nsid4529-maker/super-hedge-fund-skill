from datetime import date

from paperbet import study


def row(ftr, ps, psc, b365, bfe=None):
    r = {"FTR": ftr, "HomeTeam": "A", "AwayTeam": "B", "_date": date(2025, 1, 1), "_div": "E0"}
    for prefix, odds in (("PS", ps), ("PSC", psc), ("B365", b365), ("AvgC", psc), ("BFE", bfe)):
        if odds:
            r.update({f"{prefix}{o}": str(x) for o, x in zip("HDA", odds)})
    return r


def test_value_bet_uses_opening_prices_only():
    # Bet365 offers 2.5 on a 45% home win (EV 12.5%). The closing price must not change the decision.
    a = row("H", (2.15, 3.5, 3.6), (2.0, 3.6, 4.0), (2.5, 3.3, 3.2))
    b = row("H", (2.15, 3.5, 3.6), (2.6, 3.3, 3.0), (2.5, 3.3, 3.2))
    bets_a, bets_b = study.value_bets([a], "bookmaker", 0.04), study.value_bets([b], "bookmaker", 0.04)
    assert [x["pick"] for x in bets_a] == [x["pick"] for x in bets_b] == ["H"]
    # Only the grade differs: the price shortened in a (positive CLV) and drifted in b.
    assert bets_a[0]["clv"] > 0 > bets_b[0]["clv"]
    assert bets_a[0]["pnl"] == 1.5


def test_calibration_scores_every_method():
    rows = [row("H", None, (1.9, 3.6, 4.2), None), row("A", None, (2.4, 3.3, 3.0), None)]
    cal = study.calibration(rows)["AvgC"]
    assert cal["matches"] == 2
    assert all(cal[m]["log_loss"] > 0 for m in study.METHODS)
