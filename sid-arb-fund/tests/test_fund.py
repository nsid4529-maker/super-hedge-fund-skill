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
    return {"equity": equity, "paid_in": 100, "growth": equity / 100 - 1, "exposure": exposure, "updated": "2026-12-22T19:23", "open": bets}


def bet(capital, locked):
    return {"label": "A v B (2026-12-26)", "capital": capital, "locked": locked}


def test_register_is_complete():
    names = [s["name"] for s in REGISTER["strategies"]]
    assert len(names) == len(set(names))
    for s in REGISTER["strategies"]:
        assert s["status"] in fund.STATUSES
        assert s["pod"] and s["note"]
        assert "fund" not in s or s["fund"] in {f["name"] for f in REGISTER["funds"]}
        if s["status"] == "live paper":
            assert {"branch", "path", "start_capital", "ends"} <= s.keys()


def test_totals_leave_out_strategies_that_have_not_run():
    reg = {"name": "F", "funds": [{"name": "A", "about": "a"}, {"name": "B", "about": "b"}],
           "strategies": [strategy("x", fund="A"), strategy("y"), strategy("z", fund="B")]}
    text = fund.report(reg, {"x": data(110, 40, [bet(40, -0.5)]), "y": data(95, 20, [bet(20, 3.0)]), "z": None})
    assert "**£205.00** from £200.00 paid in (£5.00, +2.50%)" in text
    assert "not yet in equity: £2.50" in text
    assert "| z |  | not run yet |" in text
    assert "## A\n\na\n\nEquity: **£110.00**." in text
    assert "## B\n\nb\n\nNothing has run yet." in text
    assert "| A v B (2026-12-26) | £60.00 | 29% | 2 |" in text


def test_load_live_handles_missing_and_half_written_ledgers():
    s = strategy("x")
    assert fund.load_live(s, read=lambda b, p: None) is None
    with pytest.raises(SystemExit):
        fund.load_live(s, read=lambda b, p: "equity\n1\n" if p.endswith("csv") else None)


def test_load_live_reads_latest_row_and_open_bets():
    b = {"home": "A", "away": "B", "match_date": "2026-12-26", "capital": 20, "expected": -0.5}
    files = {"x/returns.csv": "ran_at,equity,open_exposure\nt1,100,0\nt2,101,20\n",
             "x/state.json": json.dumps({"bets": [{**b, "status": "open"}, {**b, "status": "settled"}]})}
    assert fund.load_live(strategy("x"), read=lambda _, p: files[p]) == {
        "equity": 101, "paid_in": 100, "growth": pytest.approx(0.01), "exposure": 20, "updated": "t2",
        "open": [{"label": "A v B (2026-12-26)", "capital": 20, "locked": -0.5}]}


def test_load_live_reads_takeover_deals():
    files = {"x/returns.csv": "date,equity,cash_only_benchmark,open,closed,bought\n2027-01-22,100.0,100.0,1,0,RFX.L\n",
             "x/state.json": json.dumps({"cash": 90, "closed": [], "open": {
                 "RFX.L": {"bought": "2027-01-22", "cost": 10.0, "shares": 1.5, "mark_p": 634}}})}
    d = fund.load_live(strategy("x", format="deals"), read=lambda _, p: files[p])
    assert d["exposure"] == 10 and d["open"][0]["label"] == "RFX.L (takeover)"


def test_load_live_reads_long_short_shares():
    s = strategy("x", format="shares")
    state = json.dumps({"equity": 101, "positions": [
        {"ticker": "V", "name": "Visa", "side": "long", "value": 7.0, "profit": 0.1},
        {"ticker": "INTC", "name": "Intel", "side": "short", "value": 4.0, "profit": 0.9}]})
    files = {"x/state.json": state}
    assert fund.load_live(s, read=lambda _, p: files.get(p)) is None  # nothing filled yet
    files["x/returns.csv"] = "date,equity,paid_in,index,open_exposure\n2027-01-22,1010,1000,102,11\n"
    d = fund.load_live(s, read=lambda _, p: files.get(p))
    assert (d["equity"], d["paid_in"], d["exposure"]) == (1010, 1000, 11)
    assert d["growth"] == pytest.approx(0.02)  # the index, not profit over money paid in
    assert [p["label"] for p in d["open"]] == ["Visa (long)", "Intel (short)"]
