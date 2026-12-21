"""Compare matched betting strategies over many simulations on real odds.

    python -m paperbet.mb_compare data/*_2425.csv data/*_2526.csv data/*_2627.csv --runs 500

Prices are real: closing prices of the UK bookmakers football-data.co.uk
carries (Bet365, Bwin, William Hill, Betfair Sportsbook, Betfred, BetVictor,
Paddy Power, Sky Bet, Ladbrokes, Coral; whichever a season has), and Betfair
Exchange closing back prices, with the lay taken one tick above. What is assumed (and
varied across runs): which UK bookmakers offer what, how often reloads come,
how quickly accounts get restricted ("gubbed"), and slippage. Each run starts
on a random date, with a £100 bank by default.

Every bet is matched (back at the bookmaker, lay at the exchange), so profit
is locked when placed. The bank limits how much can be tied up at once: like
the paper agent, each day it books matches 1 to `book_ahead_days` days ahead,
and a bet's stake and lay liability are out from booking until the day after
the match. A free bet can only be used once its qualifying match has settled.
"""

from __future__ import annotations

import argparse
import json
import random
import statistics
from collections import defaultdict
from dataclasses import asdict, dataclass, field, replace
from datetime import timedelta
from pathlib import Path

from .feeds.footballdata import UK_BOOKMAKERS
from .odds import free_bet_snr, hedge, move_ticks
from .study import load, prices

# UK bookmakers' closing prices. 1xBet and Pinnacle are left out: neither takes UK customers.
BOOK_COLUMNS = tuple(f"{code}C" for code in UK_BOOKMAKERS)
# Same sanity filter as the agent: a price >25% above the market average is a data error.
MAX_BOOKIE_OVER_AVG = 0.25
EXCHANGES = {"betfair": 0.05, "smarkets": 0.02}
# Typical UK sign-up offers (assumption): free bet size -> share of bookmakers.
SIGNUP_SIZES = ((10, .20), (20, .35), (30, .30), (40, .10), (50, .05))


@dataclass
class Strategy:
    name: str
    exchange: str = "betfair"            # "betfair", "smarkets" or "best"
    signups_per_day: int = 2
    order: str = "random"                # "random" or "biggest" first
    reloads: bool = True
    free_bet_odds: tuple[float, float] = (3.0, 10.0)
    qualifier_odds: tuple[float, float] = (2.0, 5.0)    # as the paper agent (sign-up offers usually need 2.0+)
    mug_bets: bool = False               # weekly small normal bet to look like a punter
    note: str = ""


@dataclass
class World:
    """Assumptions, drawn afresh for each run."""
    bookmakers: int = 35
    reload_prob_per_week: tuple[float, float] = (0.2, 0.5)
    reload_stake: float = 10.0
    reload_free_bet: float = 5.0
    hazard_signup: float = 0.01
    hazard_reload: tuple[float, float] = (0.03, 0.08)
    mug_hazard_factor: float = 0.5       # mug betting halves the reload hazard (assumption)
    mug_stake: float = 10.0
    mug_margin: float = 0.05             # expected loss of a mug bet at bookmaker margin
    slip_prob: float = 0.1
    minutes_per_bet: float = 10.0        # finding, placing and checking one matched pair
    free_bet_expiry_days: int = 7
    book_ahead_days: int = 4             # the agent books matches 1-4 days ahead from fixtures.csv


@dataclass
class Account:
    name: str
    column: str
    signup_free_bet: float
    signup_stake: float
    signed_up: bool = False
    restricted: bool = False


@dataclass
class Result:
    strategy: str
    profit: float
    qualifying_loss: float
    free_bet_profit: float
    reload_profit: float
    mug_cost: float
    bets: int
    hours: float
    signups: int
    restricted: int
    skipped_for_cash: int
    expired_free_bets: int
    min_cash: float


def _by_day(rows):
    days = defaultdict(list)
    for r in rows:
        ex = prices(r, "BFEC")
        if not ex:
            continue
        avg = prices(r, "AvgC")
        books = {c: p for c in BOOK_COLUMNS if (p := prices(r, c))
                 and not (avg and any(x > a * (1 + MAX_BOOKIE_OVER_AVG) for x, a in zip(p, avg)))}
        if books:
            days[r["_date"]].append((ex, books))
    return dict(sorted(days.items()))


class Sim:
    def __init__(self, s: Strategy, w: World, days: dict, start, horizon: int, bank: float,
                 rng: random.Random):
        self.s, self.w, self.days, self.rng = s, w, days, rng
        self.start, self.horizon = start, horizon
        self.cash = bank
        self.min_cash = bank
        self.locked = []                 # (release_day_index, amount)
        self.accounts = [self._account(i) for i in range(w.bookmakers)]
        if s.order == "random":
            rng.shuffle(self.accounts)
        else:
            self.accounts.sort(key=lambda a: -a.signup_free_bet)
        self.free_bets = []              # (amount, account, kind, usable from day, expiry day)
        self.reload_prob = rng.uniform(*w.reload_prob_per_week) / 7
        self.hazard_reload = rng.uniform(*w.hazard_reload)
        if s.mug_bets:
            self.hazard_reload *= w.mug_hazard_factor
        self.r = Result(s.name, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, bank)

    def _account(self, i):
        size = self.rng.choices([x for x, _ in SIGNUP_SIZES], [p for _, p in SIGNUP_SIZES])[0]
        return Account(f"book{i}", self.rng.choice(BOOK_COLUMNS), size, 10.0 if size <= 30 else 20.0)

    def _lay(self, ex_back: float):
        """Quoted lay price one tick above the exchange back price, at the strategy's exchange."""
        names = EXCHANGES if self.s.exchange == "best" else {self.s.exchange: EXCHANGES[self.s.exchange]}
        return move_ticks(ex_back, 1), min(names.values())

    def _slip(self, lay: float) -> float:
        """The lay may fill a tick worse. Drawn only for the match already chosen,
        so the pick cannot dodge slippage by favouring candidates that didn't slip."""
        return move_ticks(lay, 1) if self.rng.random() < self.w.slip_prob else lay

    def _pick(self, events, column, odds_range, score):
        """Best selection among events [(exchange, books, release day)]. Returns
        (score, back, lay after slippage, commission, release day) or None."""
        best = None
        for ex, books, release in events:
            # football-data does not carry every bookmaker every season: fall back to another soft book's price
            col = column if column in books else next(iter(books))
            for i in range(3):
                back = books[col][i]
                if not odds_range[0] <= back <= odds_range[1] or ex[i] <= 1.01:
                    continue
                lay, comm = self._lay(ex[i])
                v = score(back, lay, comm)
                if best is None or v > best[0]:
                    best = (v, back, lay, comm, release)
        if best is None:
            return None
        v, back, lay, comm, release = best
        return v, back, self._slip(lay), comm, release

    def _tie(self, release, amount):
        """Tie up amount until day index `release` (the day after the match)."""
        if amount > self.cash:
            self.r.skipped_for_cash += 1
            return False
        self.cash -= amount
        self.min_cash = min(self.min_cash, self.cash)
        self.locked.append((release, amount))
        return True

    def _release(self, d):
        keep = []
        for day, amt in self.locked:
            if day <= d:
                self.cash += amt
            else:
                keep.append((day, amt))
        self.locked = keep

    def _qualifier(self, d, events, acc, stake, kind):
        """Book a qualifier. Returns the day its free bet becomes usable, or None."""
        pick = self._pick(events, acc.column, self.s.qualifier_odds,
                          lambda b, l, c: hedge(1, b, l, c).locked_profit)
        if not pick:
            return None
        _, back, lay, comm, release = pick
        h = hedge(stake, back, lay, comm)
        if not self._tie(release, h.capital_needed):
            return None
        self.locked[-1] = (release, h.capital_needed + h.locked_profit)
        self.r.qualifying_loss += h.locked_profit
        self.r.bets += 1
        return release

    def _use_free_bets(self, d, events):
        left = []
        for amount, acc, kind, usable, expiry in self.free_bets:
            if acc.restricted and kind == "reload":
                continue
            if d < usable:                # qualifying match not settled yet
                left.append((amount, acc, kind, usable, expiry))
                continue
            pick = self._pick(events, acc.column, self.s.free_bet_odds,
                              lambda b, l, c: free_bet_snr(1, b, l, c).locked_profit)
            done = False
            if pick:
                _, back, lay, comm, release = pick
                h = free_bet_snr(amount, back, lay, comm)
                if self._tie(release, h.capital_needed):
                    self.locked[-1] = (release, h.capital_needed + h.locked_profit)
                    if kind == "signup":
                        self.r.free_bet_profit += h.locked_profit
                    else:
                        self.r.reload_profit += h.locked_profit
                    self.r.bets += 1
                    done = True
            if not done:
                if d >= expiry:
                    self.r.expired_free_bets += 1
                else:
                    left.append((amount, acc, kind, usable, expiry))
        self.free_bets = left

    def _events(self, d):
        """Matches the agent could book on day d: those 1 to book_ahead_days days ahead,
        each with the day its bets settle and their cash comes back."""
        out = []
        for k in range(1, self.w.book_ahead_days + 1):
            for ex, books in self.days.get(self.start + timedelta(days=d + k), ()):
                out.append((ex, books, d + k + 1))
        return out

    def run(self) -> Result:
        week = 0
        expiry = self.w.free_bet_expiry_days
        for d in range(self.horizon):     # one booking run per calendar day
            self._release(d)
            events = self._events(d)
            self._use_free_bets(d, events)
            todo = [a for a in self.accounts if not a.signed_up][: self.s.signups_per_day]
            for a in todo:
                usable = self._qualifier(d, events, a, a.signup_stake, "signup")
                if usable is not None:
                    a.signed_up = True
                    self.r.signups += 1
                    self.free_bets.append((a.signup_free_bet, a, "signup", usable, usable + expiry))
                    if self.rng.random() < self.w.hazard_signup:
                        a.restricted = True
            if self.s.reloads:
                for a in self.accounts:
                    if a.signed_up and not a.restricted and self.rng.random() < self.reload_prob:
                        usable = self._qualifier(d, events, a, self.w.reload_stake, "reload")
                        if usable is not None:
                            self.free_bets.append((self.w.reload_free_bet, a, "reload", usable, usable + expiry))
                            if self.rng.random() < self.hazard_reload:
                                a.restricted = True
            if self.s.mug_bets and d >= 7 * week:
                week += 1
                active = sum(a.signed_up and not a.restricted for a in self.accounts)
                cost = min(active, 3) * self.w.mug_stake * self.w.mug_margin
                self.cash -= cost
                self.r.mug_cost -= cost
                self.r.bets += min(active, 3)
        self._release(10 ** 9)
        r = self.r
        r.profit = round(r.qualifying_loss + r.free_bet_profit + r.reload_profit + r.mug_cost, 2)
        r.hours = round(r.bets * self.w.minutes_per_bet / 60, 1)
        r.restricted = sum(a.restricted for a in self.accounts)
        r.min_cash = round(self.min_cash, 2)
        return r


STRATEGIES = [
    Strategy("baseline", note="The paper agent's original set-up: Betfair, 2 sign-ups a day, reloads, free bets at odds 3-10"),
    Strategy("smarkets", exchange="smarkets", note="Same, but lay at Smarkets (2% commission)"),
    Strategy("biggest_first", order="biggest", note="Same as baseline, biggest sign-up offers first"),
    Strategy("high_odds_free_bets", free_bet_odds=(6.0, 15.0), note="Free bets at odds 6-15: keep more of each, but tie up more cash"),
    Strategy("low_odds_free_bets", free_bet_odds=(2.0, 4.0), note="Free bets at odds 2-4: keep less, tie up little cash"),
    Strategy("signups_only", reloads=False, note="No reload offers"),
    Strategy("slow_1_a_day", signups_per_day=1, note="One sign-up a day"),
    Strategy("fast_4_a_day", signups_per_day=4, note="Four sign-ups a day"),
    Strategy("reloads_with_mug_bets", mug_bets=True, note="Baseline plus weekly small normal bets to delay restriction (assumed to halve reload restriction risk)"),
    Strategy("combined", exchange="smarkets", order="biggest", free_bet_odds=(4.0, 8.0), mug_bets=True,
             note="Chosen after seeing the single changes: Smarkets, biggest first, free bets at 4-8, mug bets"),
]


def run(paths, runs=500, horizon=56, bank=100.0, seed=1, strategies=STRATEGIES, world=None):
    w = world or World()
    days = _by_day(load(paths))
    dates = list(days)
    # Start only where the window is mostly in season (football pauses in June and July).
    starts_pool = [x for i, x in enumerate(dates) if x + timedelta(days=horizon) <= dates[-1]
                   and sum(1 for y in dates[i:i + horizon] if y < x + timedelta(days=horizon)) >= 0.6 * horizon] or dates[:1]
    out = {s.name: [] for s in strategies}
    for k in range(runs):
        start = random.Random(seed + k).choice(starts_pool)
        for s in strategies:
            # Same world, start date and offer list for every strategy in run k.
            out[s.name].append(Sim(s, w, days, start, horizon, bank, random.Random(seed * 100003 + k)).run())
    return out, len(dates)


def _pct(xs, q):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(q * len(xs)))]


def summarise(out):
    rows = []
    for name, rs in out.items():
        p = [r.profit for r in rs]
        rows.append({
            "strategy": name,
            "median": round(statistics.median(p), 2), "mean": round(statistics.fmean(p), 2),
            "p5": round(_pct(p, .05), 2), "p95": round(_pct(p, .95), 2),
            "per_hour": round(statistics.fmean(r.profit for r in rs) / max(1e-9, statistics.fmean(r.hours for r in rs)), 2),
            "hours": round(statistics.fmean(r.hours for r in rs), 1),
            "signups": round(statistics.fmean(r.signups for r in rs), 1),
            "qualifying_loss": round(statistics.fmean(r.qualifying_loss for r in rs), 2),
            "signup_free_bets": round(statistics.fmean(r.free_bet_profit for r in rs), 2),
            "reloads": round(statistics.fmean(r.reload_profit for r in rs), 2),
            "mug_cost": round(statistics.fmean(r.mug_cost for r in rs), 2),
            "restricted": round(statistics.fmean(r.restricted for r in rs), 1),
            "skipped_for_cash": round(statistics.fmean(r.skipped_for_cash for r in rs), 1),
            "expired_free_bets": round(statistics.fmean(r.expired_free_bets for r in rs), 2),
            "share_losing": round(sum(x < 0 for x in p) / len(p), 3),
        })
    base = [r.profit for r in out["baseline"]]
    for row in rows:
        diff = [a.profit - b for a, b in zip(out[row["strategy"]], base)]
        sd = statistics.pstdev(diff)
        row["vs_baseline"] = round(statistics.fmean(diff), 2)
        row["beats_baseline_share"] = round(sum(x > 0 for x in diff) / len(diff), 3)
        row["t_vs_baseline"] = round(statistics.fmean(diff) / sd * len(diff) ** .5, 1) if sd > 0 else 0.0
    return sorted(rows, key=lambda r: -r["median"])


def format_table(rows, horizon, bank, runs):
    notes = {s.name: s.note for s in STRATEGIES}
    lines = [f"# Matched betting strategies: {runs} runs each, {horizon} days, £{bank:.0f} bank", "",
             "| Strategy | Median profit | 5th-95th pct | vs baseline | £/hour | Hours | Restricted accounts | Offers skipped (no cash) |",
             "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        lines.append(f"| {r['strategy']} | £{r['median']:.0f} | £{r['p5']:.0f} to £{r['p95']:.0f} | {r['vs_baseline']:+.0f} | "
                     f"£{r['per_hour']:.1f} | {r['hours']:.0f} | {r['restricted']:.1f} | {r['skipped_for_cash']:.1f} |")
    lines += ["", "## Strategies", ""] + [f"- **{n}**: {t}" for n, t in notes.items()]
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--runs", type=int, default=500)
    ap.add_argument("--days", type=int, default=56, help="calendar days per run")
    ap.add_argument("--bank", type=float, default=100.0)
    ap.add_argument("--out", default="results/mb_compare")
    a = ap.parse_args(argv)
    out, n = run(a.paths, a.runs, a.days, a.bank)
    rows = summarise(out)
    Path(a.out).mkdir(parents=True, exist_ok=True)
    table = format_table(rows, a.days, a.bank, a.runs)
    Path(a.out, f"summary_{a.days}d_{int(a.bank)}.json").write_text(json.dumps(rows, indent=1))
    Path(a.out, f"report_{a.days}d_{int(a.bank)}.md").write_text(table)
    print(table)


if __name__ == "__main__":
    main()
