import random
from datetime import datetime, timezone

import pytest

from paperbet.agent import Agent, AgentConfig, State, parse_fixtures, report
from paperbet.odds import free_bet_snr, hedge

NOW = datetime(2026, 12, 18, 12, 0, tzinfo=timezone.utc)


def _row(home, away, date="19/12/2026"):
    r = {"Div": "E0", "Date": date, "Time": "15:00", "HomeTeam": home, "AwayTeam": away,
         "AvgH": "2.40", "AvgD": "3.30", "AvgA": "3.00",
         "BFEH": "2.50", "BFED": "3.45", "BFEA": "3.15"}
    for code in ("B365", "BW", "BFD", "BV", "PP", "SKB"):
        r.update({f"{code}H": "2.45", f"{code}D": "3.30", f"{code}A": "3.00"})
    return r


def test_paper_bet_settles_to_locked_profit_both_ways():
    cfg = AgentConfig()
    fixtures = parse_fixtures([_row("A", "B")], cfg, NOW)
    for ftr in "HDA":
        state = State.new(cfg)
        ag = Agent(cfg, state, random.Random(1), NOW)
        ag.take_offers(fixtures)
        bet = state.bets[0]
        h = hedge(10, bet.back_odds, bet.lay_odds, bet.commission)
        assert bet.expected == pytest.approx(h.locked_profit, abs=0.01)
        assert bet.settle(ftr) == pytest.approx(h.locked_profit, abs=0.02)


def test_full_cycle_qualifier_then_free_bet():
    cfg = AgentConfig(reload_prob_per_run=0.0)
    state = State.new(cfg)
    fx = parse_fixtures([_row("A", "B")], cfg, NOW)
    Agent(cfg, state, random.Random(1), NOW).run(fx, {})
    assert len(state.bets) == 2 and state.cash < 100
    first = state.bets[0]
    results = {(b.div, b.match_date, b.home, b.away): "H" for b in state.bets}
    later = datetime(2026, 12, 22, 12, 0, tzinfo=timezone.utc)
    fx2 = parse_fixtures([_row("C", "D", "26/12/2026")], cfg, later)
    ag = Agent(cfg, state, random.Random(2), later)
    ag.run(fx2, results)
    assert all(b.status == "settled" for b in state.bets[:2])
    free = [b for b in state.bets if b.free_bet]
    assert len(free) == 2 and free[0].back_stake == cfg.signup_free_bet
    snr = free_bet_snr(20, free[0].back_odds, free[0].lay_odds, free[0].commission)
    assert free[0].expected == pytest.approx(snr.locked_profit, abs=0.01)
    assert first.bookmaker in report(state, cfg, ag)
    # equity = start + settled pnl (open bets carry their reserved capital)
    settled = sum(b.pnl for b in state.bets if b.status == "settled")
    assert state.equity == pytest.approx(100 + settled, abs=0.01)


def test_skips_matches_starting_soon_and_stale_exchange_prices():
    cfg = AgentConfig()
    soon = datetime(2026, 12, 19, 14, 30, tzinfo=timezone.utc)
    assert parse_fixtures([_row("A", "B")], cfg, soon) == []
    stale = _row("A", "B")
    stale["BFEA"] = "1.05"
    assert parse_fixtures([stale], cfg, NOW) == []


def test_state_round_trip(tmp_path):
    cfg = AgentConfig()
    state = State.new(cfg)
    Agent(cfg, state, random.Random(1), NOW).run(parse_fixtures([_row("A", "B")], cfg, NOW), {})
    state.save(tmp_path / "s.json")
    again = State.load(tmp_path / "s.json", cfg)
    assert again.cash == pytest.approx(state.cash, abs=0.01)
    assert [b.bet_id for b in again.bets] == [b.bet_id for b in state.bets]


def test_demo_replays_without_peeking(tmp_path):
    from datetime import date

    from paperbet.agent import demo

    def fake_fetch(url):
        if "/E0.csv" not in url:
            return []
        r1 = _row("A", "B", "06/11/2026") | {"FTR": "H"}
        r2 = _row("C", "D", "13/11/2026") | {"FTR": "A"}
        return [r1, r2]

    text = demo(date(2026, 11, 3), 2, tmp_path, fetch=fake_fetch)
    assert "Run 1: Tue 03 Nov" in text
    state = State.load(tmp_path / "state.json", AgentConfig())
    first = [b for b in state.bets if b.home == "A"]
    # booked before kick-off on 6 Nov, settled only after it was played
    assert first and first[0].created < "2026-11-06" and first[0].status == "settled"


def test_returns_ledger_appends(tmp_path):
    from paperbet.agent import append_returns, returns_row, returns_table

    cfg = AgentConfig()
    state = State.new(cfg)
    ag = Agent(cfg, state, random.Random(1), NOW)
    ag.run(parse_fixtures([_row("A", "B")], cfg, NOW), {})
    path = tmp_path / "returns.csv"
    append_returns(path, returns_row(state, cfg, ag))
    rows = append_returns(path, returns_row(state, cfg, ag))
    assert len(rows) == 2 and rows[0]["equity"] == "100.0"
    assert float(rows[0]["open_exposure"]) > 0
    assert "Returns ledger" in returns_table(rows)


def test_free_bets_share_cash_so_several_fit():
    cfg = AgentConfig()
    rows = [_row("A", "B"), _row("C", "D")]
    for r in rows:  # one long shot (big liability) and one shorter price per match
        r.update({"B365A": "7.0", "BWA": "7.0", "BFDA": "7.0", "BFEA": "7.6", "AvgA": "7.0",
                  "AvgH": "1.55", "BFEH": "1.66", "B365H": "1.55", "BWH": "1.55", "BFDH": "1.55"})
    fx = parse_fixtures(rows, cfg, NOW)
    state = State.new(cfg)
    state.cash = 120.0
    for b in ("Bet365", "Bwin", "Betfred"):
        state.accounts[b].free_bets.append({"amount": 20.0, "kind": "signup", "from_bet": 0})
    ag = Agent(cfg, state, random.Random(1), NOW)
    ag.use_free_bets(fx)
    # The long shot keeps most but ties up ~£100, so only one would fit;
    # sharing cash puts all three on the draw instead.
    assert len(ag.picks) == 3
    assert all(p.selection == "D" for p in ag.picks)
    assert sum(p.capital for p in ag.picks) <= 120.0


def test_profiles_keep_separate_state(tmp_path, monkeypatch):
    from paperbet import agent as A

    assert A.PROFILES["smarkets"]["commission"] == 0.02
    assert A.PROFILES["betfair"]["commission"] == 0.05
    assert A.PROFILES["smarkets"]["state_dir"] != A.PROFILES["betfair"]["state_dir"]
    fx = tmp_path / "fixtures.csv"
    row = _row("A", "B")
    fx.write_text(",".join(row) + "\n" + ",".join(row.values()) + "\n")
    monkeypatch.setitem(A.PROFILES, "betfair", {**A.PROFILES["betfair"], "state_dir": tmp_path / "bf"})
    A.main(["run", "--profile", "betfair", "--fixtures", str(fx), "--now", "2026-12-18T12:00"])
    state = A.State.load(tmp_path / "bf" / "state.json", A.AgentConfig())
    assert state.bets and all(b.commission == 0.05 for b in state.bets)


def test_after_phase_end_only_free_bets_no_new_offers():
    cfg = AgentConfig(reload_prob_per_run=0.0, phase_end="2026-12-20")
    state = State.new(cfg)
    Agent(cfg, state, random.Random(1), NOW).run(parse_fixtures([_row("A", "B")], cfg, NOW), {})
    assert len(state.bets) == 2  # before the end: sign-ups taken
    results = {(b.div, b.match_date, b.home, b.away): "H" for b in state.bets}
    later = datetime(2026, 12, 22, 12, 0, tzinfo=timezone.utc)
    fx2 = parse_fixtures([_row("C", "D", "26/12/2026"), _row("E", "F", "26/12/2026")], cfg, later)
    Agent(cfg, state, random.Random(2), later).run(fx2, results)
    new = state.bets[2:]
    assert new and all(b.free_bet for b in new)  # earned free bets used, no new qualifiers
