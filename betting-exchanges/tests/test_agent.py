import random
from datetime import datetime, timedelta, timezone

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
    cfg = AgentConfig(reload_prob_per_day=0.0)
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
    cfg = AgentConfig(reload_prob_per_day=0.0, phase_end="2026-12-20")
    state = State.new(cfg)
    Agent(cfg, state, random.Random(1), NOW).run(parse_fixtures([_row("A", "B")], cfg, NOW), {})
    assert len(state.bets) == 2  # before the end: sign-ups taken
    results = {(b.div, b.match_date, b.home, b.away): "H" for b in state.bets}
    later = datetime(2026, 12, 22, 12, 0, tzinfo=timezone.utc)
    fx2 = parse_fixtures([_row("C", "D", "26/12/2026"), _row("E", "F", "26/12/2026")], cfg, later)
    Agent(cfg, state, random.Random(2), later).run(fx2, results)
    new = state.bets[2:]
    assert new and all(b.free_bet for b in new)  # earned free bets used, no new qualifiers


def test_drops_bookmaker_price_far_above_market():
    # Real case: Paddy Power 5.0 on PSG away when the market average was ~1.6
    r = _row("A", "B")
    r["PPA"] = "9.0"
    fx = parse_fixtures([r], AgentConfig(), NOW)
    assert "Paddy Power" not in fx[0].back and "Bet365" in fx[0].back


def _signed_up_state(cfg, log=()):
    state = State.new(cfg)
    for a in state.accounts.values():
        a.signup_done = True
    state.log = list(log)
    return state


def test_reload_rate_is_per_day_not_per_run():
    cfg = AgentConfig()
    fx = parse_fixtures([_row("A", "B")], cfg, NOW)
    # Twice a week (3.5 days apart) keeps the old 0.3 per run.
    assert 1 - (1 - cfg.reload_prob_per_day) ** 3.5 == pytest.approx(0.3, abs=0.005)
    # Daily runs: over many days, about 0.097 reloads per account per day, not 0.3.
    offers, days = 0, 200
    for d in range(days):
        now = datetime(2027, 1, 1, 19, 0, tzinfo=timezone.utc) + timedelta(days=d)
        prev = (now - timedelta(days=1)).isoformat()[:16]
        state = _signed_up_state(cfg, [f"{prev} run 1: x"])
        state.cash = 10_000
        ag = Agent(cfg, state, None, now)
        # a match two days ahead of each run (a past match would now be refused by the risk check)
        ag.take_offers(parse_fixtures([_row("A", "B", (now + timedelta(days=2)).strftime("%d/%m/%Y"))], cfg, now))
        offers += sum(b.kind == "reload_qualifier" for b in state.bets)
    rate = offers / (days * 6)          # 6 bookmakers price the test match
    assert 0.07 < rate < 0.13


def test_signups_capped_per_week_whatever_the_schedule():
    cfg = AgentConfig(reload_prob_per_day=0.0)
    state = State.new(cfg)
    fx = parse_fixtures([_row("A", "B", "25/12/2026")], cfg, NOW)
    for d in range(4):                 # four daily runs
        Agent(cfg, state, None, NOW + timedelta(days=d)).run(fx, {})
    assert sum(b.kind == "signup_qualifier" for b in state.bets) == cfg.signups_per_week


def test_both_agents_get_the_same_offers_and_restrictions():
    fx = parse_fixtures([_row("A", "B")], AgentConfig(), NOW)
    picks = []
    for c, seed in ((0.02, 1), (0.05, 99)):
        cfg = AgentConfig(commission=c, hazard_per_reload=0.5)
        state = _signed_up_state(cfg, ["2026-12-15T19:23 run 3: x"])
        Agent(cfg, state, random.Random(seed), NOW).take_offers(fx)
        picks.append(([b.bookmaker for b in state.bets],
                      sorted(a.name for a in state.accounts.values() if a.restricted)))
    assert picks[0] == picks[1] and picks[0][0]


def test_free_bet_fallback_takes_the_smallest_lay_and_skips_unplaceable():
    cfg = AgentConfig()
    fx = parse_fixtures([_row("A", "B")], cfg, NOW)
    state = State.new(cfg)
    state.cash = 30.0
    state.accounts["Bet365"].free_bets.append({"amount": 20.0, "kind": "signup", "from_bet": 0})
    state.accounts["Bwin"].free_bets.append({"amount": 20.0, "kind": "signup", "from_bet": 0})
    # Ladbrokes prices nothing here, so its free bet must not take a share.
    state.accounts["Ladbrokes"].free_bets.append({"amount": 20.0, "kind": "signup", "from_bet": 0})
    ag = Agent(cfg, state, None, NOW)
    ag.use_free_bets(fx)
    # Liabilities: home ~£17.6, away ~£27.9, draw ~£33. £15 shares fit nothing, so the
    # fallback takes the smallest lay (home), not the best keeper that fits £30 (away).
    assert [p.selection for p in ag.picks] == ["H"]
    # With three shares of £10 nothing would have been placed at all.
    assert state.accounts["Ladbrokes"].free_bets


def test_demo_refuses_live_folders(tmp_path, monkeypatch):
    from paperbet import agent as A
    monkeypatch.setitem(A.PROFILES, "betfair", {**A.PROFILES["betfair"], "state_dir": tmp_path / "bf"})
    monkeypatch.setattr(A, "demo", lambda *a, **k: pytest.fail("demo ran"))
    for d in (tmp_path / "bf", A.PROFILES["smarkets"]["state_dir"]):
        with pytest.raises(SystemExit):
            A.main(["demo", "--state-dir", str(d)])


def test_risk_check_blocks_palpable_error_and_kickoff_too_close():
    from paperbet.agent import Fixture
    cfg = AgentConfig()
    state = State.new(cfg)
    ag = Agent(cfg, state, random.Random(1), NOW)
    fx = Fixture("E0", "2026-12-19", "2026-12-19 15:00", "A", "B", {}, {"H": 2.5, "D": 3.4, "A": 3.1})
    bookie = next(iter(state.accounts))
    h = hedge(10, 3.2, 2.5, cfg.commission)   # back 28% above lay: looks like a pricing error
    assert ag._book("signup_qualifier", bookie, fx, "H", 3.2, 2.5, h, False) is None
    assert "palpable" in ag.notes[-1] and not state.bets
    soon = Fixture("E0", "2026-12-18", "2026-12-18 12:05", "A", "B", {}, {"H": 2.5, "D": 3.4, "A": 3.1})
    h = hedge(10, 2.45, 2.5, cfg.commission)
    assert ag._book("signup_qualifier", bookie, soon, "H", 2.45, 2.5, h, False) is None
    assert "minutes to start" in ag.notes[-1]
    assert ag._book("signup_qualifier", bookie, fx, "H", 2.45, 2.5, h, False) is not None


def test_download_gate_refuses_html(monkeypatch):
    import io as _io
    from paperbet import agent as agent_mod
    from paperbet.risk import DataError

    class Resp(_io.BytesIO):
        def __enter__(self): return self
        def __exit__(self, *a): return False
    page = b"<!DOCTYPE html><html><head><title>Domain parked</title></head>" + b" " * 400
    monkeypatch.setattr(agent_mod.urllib.request, "urlopen", lambda req, timeout=30: Resp(page))
    with pytest.raises(DataError):
        agent_mod._fetch_csv("https://example.invalid/fixtures.csv")


def test_trial_uses_only_real_offers_and_credits_tokens_with_expiry():
    from paperbet.agent import trial_config, worst_odds, copy_sheet
    cfg = trial_config()
    cfg.signups_per_week = 10
    cfg.signups_per_run = 10
    state = State.new(cfg)
    state.cash = 1000.0
    Agent(cfg, state, None, NOW).run(parse_fixtures([_row("A", "B")], cfg, NOW), {})
    names = {b.bookmaker for b in state.bets}
    assert names and names <= set(cfg.offers) and "Bwin" not in names
    pp = [b for b in state.bets if b.bookmaker == "Paddy Power"]
    assert pp and pp[0].back_stake == 5.0
    for b in state.bets:
        lo_back, hi_lay, floor = worst_odds(b, cfg)
        assert lo_back <= b.back_odds and hi_lay >= b.lay_odds
        assert lo_back >= cfg.offers[b.bookmaker].qual_min_odds
        assert floor == pytest.approx(b.expected - 0.05 * b.back_stake, abs=0.01)
    assert "place the lay first" in copy_sheet(state, cfg, "test")
    results = {(b.div, b.match_date, b.home, b.away): "H" for b in state.bets}
    later = datetime(2026, 12, 22, 12, 0, tzinfo=timezone.utc)
    ag = Agent(cfg, state, None, later)
    ag.settle(results)
    sky = state.accounts["Sky Bet"].free_bets
    assert [f["amount"] for f in sky] == [10.0, 10.0, 10.0] and sky[0]["expires"] == "2027-01-21"
    bf = state.accounts["Betfred"].free_bets
    assert bf[0]["expires"] == "2026-12-29"
    # past expiry, unused tokens are dropped with a note
    ag2 = Agent(cfg, state, None, datetime(2026, 12, 30, 12, 0, tzinfo=timezone.utc))
    ag2.use_free_bets([])
    assert not state.accounts["Betfred"].free_bets and any("expired" in n for n in ag2.notes)
    assert state.accounts["Sky Bet"].free_bets


def test_trial_free_bet_worst_odds_stay_within_50p_per_10():
    from paperbet.agent import trial_config, worst_odds, PaperBet
    from paperbet.odds import free_bet_snr
    cfg = trial_config()
    h = free_bet_snr(10, 3.0, 3.1, 0.02)
    b = PaperBet(1, "", "signup_free_bet", "Sky Bet", "E0", "2026-12-26", "15:00", "A", "B", "H",
                 3.0, 10.0, True, 3.1, round(h.lay_stake, 2), 0.02, round(h.locked_profit, 2), round(h.liability, 2))
    lo_back, hi_lay, floor = worst_odds(b, cfg)
    assert floor == pytest.approx(h.locked_profit - 0.5, abs=0.01)
    assert lo_back < 3.0 and hi_lay > 3.1
    assert free_bet_snr(10, lo_back, 3.1, 0.02).locked_profit >= floor
    assert free_bet_snr(10, 3.0, hi_lay, 0.02).locked_profit >= floor
