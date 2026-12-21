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
    events = [([2.5, 3.4, 3.0], {"B365C": [2.6, 3.5, 3.1]}, 3),
              ([2.2, 3.4, 3.4], {"B365C": [2.3, 3.5, 3.5]}, 4)]
    _, back, lay, _, _ = sim._pick(events, "B365C", (2.0, 5.0),
                                lambda b, l, c: m.hedge(1, b, l, c).locked_profit)
    assert Rng.calls == 1
    quoted = {2.6: 2.5, 3.5: 3.4, 3.1: 3.0, 2.3: 2.2}[back]
    assert lay == move_ticks(move_ticks(quoted, 1), 1)


def test_cash_is_tied_up_until_the_match_and_free_bets_wait_for_it():
    """Bets are booked days ahead (like the agent): cash comes back the day after
    the match, and the free bet can't be used until the qualifier has settled."""
    import random
    from datetime import date, timedelta
    start = date(2025, 1, 1)
    match = ([2.5, 3.4, 3.0], {"B365C": [2.6, 3.5, 3.1]})
    days = {start + timedelta(days=3): [match], start + timedelta(days=6): [match]}
    s = m.Strategy("t", signups_per_day=1, reloads=False)
    sim = m.Sim(s, m.World(bookmakers=1, slip_prob=0.0, book_ahead_days=4), days, start, 10, 100.0,
                random.Random(0))
    sim.accounts[0].column = "B365C"
    events = sim._events(0)
    assert [e[2] for e in events] == [4]          # day-3 match settles on day 4
    usable = sim._qualifier(0, events, sim.accounts[0], 10.0, "signup")
    assert usable == 4 and sim.locked[0][0] == 4
    sim.free_bets.append((20.0, sim.accounts[0], "signup", usable, usable + 7))
    sim._use_free_bets(1, sim._events(1))         # day 1: qualifier still open
    assert sim.r.free_bet_profit == 0 and len(sim.free_bets) == 1


def test_no_bookmakers_that_refuse_uk_customers():
    assert not any(c.startswith(("1XB", "PS")) for c in m.BOOK_COLUMNS)
    assert m.Strategy("x").qualifier_odds[0] >= 2.0


def test_drops_impossible_bookmaker_prices():
    from datetime import date
    r = {"_date": date(2026, 8, 23), "BFECH": "4.0", "BFECD": "4.0", "BFECA": "1.6",
         "AvgCH": "4.2", "AvgCD": "4.0", "AvgCA": "1.55",
         "B365CH": "4.2", "B365CD": "4.0", "B365CA": "1.55",
         "PPCH": "4.2", "PPCD": "4.0", "PPCA": "5.0"}     # Paddy Power 5.0 on a 1.55 shot
    books = m._by_day([r])[date(2026, 8, 23)][0][1]
    assert "B365C" in books and "PPC" not in books
