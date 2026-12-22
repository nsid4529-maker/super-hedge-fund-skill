import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import fund

REGISTER = json.loads((fund.HERE / "fund.json").read_text())


def strategy(name, **kw):
    return {"name": name, "pod": "P", "status": "live paper", "branch": "b", "path": name,
            "start_capital": 100, "ends": "2027-01-21", "note": "n", **kw}


def data(equity, exposure, bets):
    return {"rows": [{"equity": str(equity), "open_exposure": str(exposure), "ran_at": "2026-12-22T19:23"}],
            "open": bets}


def bet(capital, expected):
    return {"home": "A", "away": "B", "match_date": "2026-12-26", "capital": capital, "expected": expected}


def test_register_is_complete():
    names = [s["name"] for s in REGISTER["strategies"]]
    assert len(names) == len(set(names))
    for s in REGISTER["strategies"]:
        assert s["status"] in fund.STATUSES
        assert s["pod"] and s["note"]
        if s["status"] == "live paper":
            assert {"branch", "path", "start_capital", "ends"} <= s.keys()


def test_totals_leave_out_strategies_that_have_not_run():
    reg = {"name": "F", "strategies": [strategy("x"), strategy("y"), strategy("z")]}
    text = fund.report(reg, {"x": data(110, 40, [bet(40, -0.5)]), "y": data(95, 20, [bet(20, 3.0)]), "z": None})
    assert "**£205.00** from £200.00 started (£5.00, +2.50%)" in text
    assert "not yet in equity: £2.50" in text
    assert "| z | not run yet |" in text
    assert "| A v B (2026-12-26) | £60.00 | 29% | 2 |" in text


def test_load_live_handles_missing_and_half_written_ledgers():
    s = strategy("x")
    assert fund.load_live(s, read=lambda b, p: None) is None
    with pytest.raises(SystemExit):
        fund.load_live(s, read=lambda b, p: "equity\n1\n" if p.endswith("csv") else None)


def test_load_live_keeps_only_open_bets():
    files = {"x/returns.csv": "ran_at,equity\nt1,100\nt2,101\n",
             "x/state.json": json.dumps({"bets": [{"status": "open"}, {"status": "settled"}]})}
    d = fund.load_live(strategy("x"), read=lambda b, p: files[p])
    assert d["rows"][-1]["equity"] == "101" and len(d["open"]) == 1
