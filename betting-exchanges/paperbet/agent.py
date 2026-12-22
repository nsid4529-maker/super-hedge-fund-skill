"""Paper matched-betting agent. Runs on its own a few times a week.

Each run it:
1. Downloads results and settles open paper bets.
2. Downloads upcoming fixtures with real bookmaker and Betfair Exchange prices
   (football-data.co.uk fixtures.csv, published Tuesday and Friday).
3. Works through its offer queue: one sign-up offer per bookmaker, then
   occasional reload offers, using free bets once their qualifying bet settles.
4. For each, picks the real upcoming match that loses least (qualifier) or
   keeps most (free bet), sizes the exchange lay, and books it on paper.
5. Writes a markdown report with the bankroll, open bets and this run's picks.

Prices and results are real. The offers are ASSUMED (we have no feed of real
bookmaker promotions), and so is account restriction. Nothing is ever bet.

    python3 -m paperbet.agent run          # one cycle
    python3 -m paperbet.agent report       # print the latest report
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import random
import urllib.request
from dataclasses import asdict, dataclass, field
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from .feeds.footballdata import UK_BOOKMAKERS, _f, _parse_date
from . import quant, risk
from .odds import free_bet_snr, hedge, move_ticks

FIXTURES_URL = "https://www.football-data.co.uk/fixtures.csv"
RESULTS_URL = "https://www.football-data.co.uk/mmz4281/{season}/{div}.csv"
UK_DIVS = ("E0", "E1", "E2", "E3", "EC", "SC0", "SC1", "SC2", "SC3")
# Every league in fixtures.csv. Matched betting is pure maths: any match a UK
# bookmaker prices and Betfair Exchange lays at a sane price will do.
ALL_DIVS = UK_DIVS + ("B1", "D1", "D2", "F1", "F2", "G1", "I1", "I2", "N1", "P1",
                      "SP1", "SP2", "T1")
OUTCOMES = ("H", "D", "A")
UK_TZ = ZoneInfo("Europe/London")
STATE_DIR = Path(__file__).resolve().parent.parent / "agent_state"
# Parallel paper agents (Siddarth, 21 Dec 2026: "commit both models").
PROFILES = {
    "smarkets": {"state_dir": STATE_DIR, "commission": 0.02, "exchange": "Smarkets"},
    "betfair": {"state_dir": STATE_DIR.parent / "agent_state_betfair", "commission": 0.05,
                "exchange": "Betfair"},
    # Two-week copyable trial (Siddarth, 22 Dec 2026): real offers only, no assumed
    # reloads or restrictions, and every pick carries the worst odds at which it still works.
    "trial": {"state_dir": STATE_DIR.parent / "agent_state_trial", "commission": 0.02,
              "exchange": "Smarkets", "trial": True},
}


@dataclass
class AgentConfig:
    start_bankroll: float = 100.0
    commission: float = 0.02             # Smarkets (lays priced off Betfair Exchange, assumed to match); was Betfair 5% until 21 Dec 2026
    lay_ticks: int = 1                   # assumed lay = back + 1 tick
    max_exchange_gap: float = 0.05       # skip stale-looking exchange prices
    max_bookie_over_avg: float = 0.25    # drop a bookmaker price >25% above the market
                                         # average: a data error or a palp that would be voided
    signup_qualifying_stake: float = 10.0
    signup_free_bet: float = 20.0
    signups_per_run: int = 2
    # Rates are per day/week, not per run, so the run schedule (twice a week,
    # daily since 21 Dec 2026) doesn't change how many offers turn up.
    signups_per_week: int = 4            # the old pace: 2 per run, 2 runs a week
    reload_prob_per_day: float = 0.097   # = 0.3 per run at 2 runs a week
    reload_qualifying_stake: float = 10.0
    reload_free_bet: float = 5.0
    hazard_per_signup: float = 0.01
    hazard_per_reload: float = 0.04
    qualifying_odds: tuple[float, float] = (2.0, 5.0)
    free_bet_odds: tuple[float, float] = (2.0, 4.0)   # Siddarth 21 Dec: 2-4 (mb_compare: ~2x profit with £100)
    # Cash-aware free bets (Siddarth, 21 Dec): split free cash across all waiting
    # free bets and pick the best-keeping selection whose lay liability fits its
    # share, so several run at once instead of one big high-odds lay.
    share_cash_across_free_bets: bool = True
    min_hours_ahead: float = 2.0         # don't pick matches about to start
    leagues: tuple[str, ...] = ALL_DIVS  # set to UK_DIVS for UK football only
    # Optional end date: after it the agent takes no new offers, only uses free bets
    # already earned and settles what is open. Was 2027-01-21 (21 Dec 2026, "a one month
    # strategy"); removed 22 Dec 2026 after "Ok fine one fund for matched betting":
    # matched betting carries on while real offers last. The trial profile sets its own.
    phase_end: str | None = None
    # Trial mode: real offers (name -> offers.Offer) instead of assumed ones, and the
    # tolerances behind each pick's "worst odds that still work".
    offers: dict | None = None
    copy_slack_frac: float = 0.05        # a copied pick may lock in at most 5% of its stake
                                         # (50p per £10) less than planned


def trial_config(commission: float = 0.02) -> "AgentConfig":
    from .offers import REAL_OFFERS
    return AgentConfig(commission=commission, offers=REAL_OFFERS, reload_prob_per_day=0.0,
                       hazard_per_signup=0.0, hazard_per_reload=0.0, phase_end="2027-01-05")


@dataclass
class PaperBet:
    bet_id: int
    created: str
    kind: str                # signup_qualifier, signup_free_bet, reload_...
    bookmaker: str
    div: str
    match_date: str
    kickoff: str
    home: str
    away: str
    selection: str           # H, D or A
    back_odds: float
    back_stake: float
    free_bet: bool
    lay_odds: float
    lay_stake: float
    commission: float
    expected: float
    capital: float
    status: str = "open"     # open, settled, void
    result: str = ""
    pnl: float = 0.0
    settled: str = ""

    def settle(self, ftr: str) -> float:
        won = ftr == self.selection
        if won:
            back = self.back_stake * (self.back_odds - 1)
            lay = -self.lay_stake * (self.lay_odds - 1)
        else:
            back = 0.0 if self.free_bet else -self.back_stake
            lay = self.lay_stake * (1 - self.commission)
        # commission only applies to the exchange leg when it wins
        return round(back + lay, 2)


@dataclass
class Account:
    name: str
    signup_done: bool = False
    restricted: bool = False
    free_bets: list[dict] = field(default_factory=list)  # {amount, kind, from_bet}
    reloads: int = 0


@dataclass
class State:
    cash: float
    accounts: dict[str, Account]
    bets: list[PaperBet]
    next_id: int = 1
    runs: int = 0
    log: list[str] = field(default_factory=list)

    @property
    def last_run(self) -> datetime | None:
        """When the agent last ran, from the newest log line ("2026-12-21T14:53 run 2: ...")."""
        for line in reversed(self.log):
            try:
                return datetime.fromisoformat(line[:16]).replace(tzinfo=timezone.utc)
            except ValueError:
                continue
        return None

    @classmethod
    def new(cls, cfg: AgentConfig) -> "State":
        return cls(cfg.start_bankroll,
                   {n: Account(n) for n in UK_BOOKMAKERS.values()}, [])

    @classmethod
    def load(cls, path: Path, cfg: AgentConfig) -> "State":
        if not path.exists():
            return cls.new(cfg)
        d = json.loads(path.read_text())
        accounts = {k: Account(**v) for k, v in d["accounts"].items()}
        for name in UK_BOOKMAKERS.values():
            accounts.setdefault(name, Account(name))
        return cls(d["cash"], accounts, [PaperBet(**b) for b in d["bets"]],
                   d["next_id"], d["runs"], d.get("log", []))

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        d = {"cash": round(self.cash, 2), "next_id": self.next_id, "runs": self.runs,
             "accounts": {k: asdict(v) for k, v in self.accounts.items()},
             "bets": [asdict(b) for b in self.bets], "log": self.log[-200:]}
        path.write_text(json.dumps(d, indent=1))

    @property
    def reserved(self) -> float:
        return sum(b.capital for b in self.bets if b.status == "open")

    @property
    def equity(self) -> float:
        return self.cash + self.reserved


# -- data -------------------------------------------------------------------

def _decode(data: bytes) -> str:
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return data.decode("latin-1")


def _fetch_csv(url: str) -> list[dict]:
    req = urllib.request.Request(url, headers={"User-Agent": "paperbet/0.1"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        raw = resp.read()
    risk.check_odds_bytes(raw, url)  # refuse HTML error pages, truncated files and impossible odds
    return list(csv.DictReader(io.StringIO(_decode(raw))))


def season_code(d: date) -> str:
    start = d.year if d.month >= 7 else d.year - 1
    return f"{start % 100:02d}{(start + 1) % 100:02d}"


def _key(div, d, home, away) -> tuple:
    return (div, d, home.strip(), away.strip())


def load_results(divs: set[str], today: date, fetch=_fetch_csv) -> dict[tuple, str]:
    out = {}
    for div in divs:
        try:
            rows = fetch(RESULTS_URL.format(season=season_code(today), div=div))
        except Exception:
            continue
        for r in rows:
            if r.get("FTR") in OUTCOMES and r.get("Date"):
                out[_key(div, _parse_date(r["Date"]).isoformat(), r["HomeTeam"],
                         r["AwayTeam"])] = r["FTR"]
    return out


@dataclass
class Fixture:
    div: str
    match_date: str
    kickoff: str
    home: str
    away: str
    back: dict[str, dict[str, float]]   # bookmaker -> outcome -> odds
    exchange: dict[str, float]          # outcome -> Betfair back


def parse_fixtures(rows: list[dict], cfg: AgentConfig, now: datetime) -> list[Fixture]:
    out = []
    for r in rows:
        div = (r.get("Div") or "").lstrip("\ufeff")
        if div not in cfg.leagues or not r.get("Date"):
            continue
        d = _parse_date(r["Date"])
        hh, _, mm = (r.get("Time") or "15:00").partition(":")
        ko = datetime(d.year, d.month, d.day, int(hh or 15), int(mm or 0), tzinfo=UK_TZ)
        if (ko - now).total_seconds() < cfg.min_hours_ahead * 3600:
            continue
        avg = [_f(r, f"Avg{o}") for o in OUTCOMES]
        bfe = [_f(r, f"BFE{o}") for o in OUTCOMES]
        if None in avg or None in bfe:
            continue
        inv = [1 / a for a in avg]
        probs = [x / sum(inv) for x in inv]
        if any(abs(b * p - 1) > cfg.max_exchange_gap for b, p in zip(bfe, probs)):
            continue
        back = {}
        for code, name in UK_BOOKMAKERS.items():
            prices = {o: _f(r, f"{code}{o}") for o in OUTCOMES}
            if all(prices.values()) and all(
                    prices[o] <= avg[i] * (1 + cfg.max_bookie_over_avg)
                    for i, o in enumerate(OUTCOMES)):
                back[name] = prices
        out.append(Fixture(div, d.isoformat(), ko.strftime("%Y-%m-%d %H:%M"),
                           r["HomeTeam"].strip(), r["AwayTeam"].strip(), back,
                           dict(zip(OUTCOMES, bfe))))
    return out


# -- the agent --------------------------------------------------------------

class Agent:
    def __init__(self, cfg: AgentConfig, state: State, rng: random.Random | None, now: datetime):
        # rng is kept for callers but no longer drawn from: see _chance.
        self.cfg, self.state, self.rng, self.now = cfg, state, rng, now
        self.picks: list[PaperBet] = []
        self.settled_now: list[PaperBet] = []
        self.notes: list[str] = []

    def settle(self, results: dict[tuple, str]) -> None:
        for b in self.state.bets:
            if b.status != "open":
                continue
            ftr = results.get(_key(b.div, b.match_date, b.home, b.away))
            if ftr is None:
                if date.fromisoformat(b.match_date) < self.now.date() - timedelta(days=10):
                    b.status, b.settled = "void", self.now.isoformat()[:10]
                    self.state.cash += b.capital
                    self.notes.append(f"Voided bet {b.bet_id}: no result found after 10 days")
                continue
            b.result, b.pnl = ftr, b.settle(ftr)
            b.status, b.settled = "settled", self.now.isoformat()[:10]
            self.state.cash += b.capital + b.pnl
            self.settled_now.append(b)
            if b.kind.endswith("qualifier") and self.cfg.offers:
                offer = self.cfg.offers[b.bookmaker]
                expires = (self.now.date() + timedelta(days=offer.expiry_days)).isoformat()
                for amt in offer.free_bets:
                    self.state.accounts[b.bookmaker].free_bets.append(
                        {"amount": amt, "kind": "signup", "from_bet": b.bet_id, "expires": expires})
            elif b.kind.endswith("qualifier"):
                acc = self.state.accounts[b.bookmaker]
                amount = (self.cfg.signup_free_bet if b.kind.startswith("signup")
                          else self.cfg.reload_free_bet)
                acc.free_bets.append({"amount": amount, "kind": b.kind.split("_")[0],
                                      "from_bet": b.bet_id})

    def _best(self, bookie: str, fixtures: list[Fixture], odds_range, score, fits=None):
        lo, hi = odds_range
        best = None
        for fx in fixtures:
            prices = fx.back.get(bookie)
            if not prices:
                continue
            for o in OUTCOMES:
                b = prices[o]
                if not lo <= b <= hi:
                    continue
                lay = move_ticks(fx.exchange[o], self.cfg.lay_ticks)
                if fits is not None and not fits(b, lay):
                    continue
                s = score(b, lay)
                if best is None or s > best[0]:
                    best = (s, fx, o, b, lay)
        return best

    def _start_time(self, fx: Fixture) -> datetime | None:
        text = fx.kickoff if len(fx.kickoff) > 5 else f"{fx.match_date} {fx.kickoff}"
        try:
            t = datetime.strptime(text, "%Y-%m-%d %H:%M")
        except ValueError:
            return None
        return t.replace(tzinfo=UK_TZ)

    def _book(self, kind, bookie, fx, sel, back, lay, h, free) -> PaperBet | None:
        acc = self.state.accounts.get(bookie)
        chk = risk.check_matched_bet(
            back, lay, h.lay_stake, start_time=self._start_time(fx), now=self.now, bookmaker=bookie,
            restricted=bool(acc and acc.restricted and kind.endswith("qualifier")),  # free bets already credited stay usable
            back_stake=0.0 if free else h.back_stake)
        if not chk.ok:
            self.notes.append(f"Risk check blocked {kind} at {bookie} ({fx.home} v {fx.away}): "
                              + "; ".join(chk.problems))
            return None
        if h.capital_needed > self.state.cash:
            self.notes.append(f"Not enough free cash for {kind} at {bookie} "
                              f"(needs £{h.capital_needed:.2f}, have £{self.state.cash:.2f})")
            return None
        bet = PaperBet(self.state.next_id, self.now.isoformat()[:16], kind, bookie, fx.div,
                       fx.match_date, fx.kickoff, fx.home, fx.away, sel, back,
                       round(h.back_stake, 2), free, lay, round(h.lay_stake, 2),
                       self.cfg.commission, round(h.locked_profit, 2),
                       round(h.capital_needed, 2))
        self.state.next_id += 1
        self.state.cash -= bet.capital
        self.state.bets.append(bet)
        self.picks.append(bet)
        return bet

    def _chance(self, *key: str) -> float:
        """A uniform draw fixed by the UK date and what it is for (bookmaker,
        offer kind). Two agents running on the same day get the same reload
        offers and restrictions, so their gap measures commission, not luck."""
        day = self.now.astimezone(UK_TZ).date().isoformat()
        return random.Random("|".join((day, *key))).random()

    def _days_since_last_run(self) -> float:
        last = self.state.last_run
        if last is None:
            return 1.0
        return min(max((self.now - last).total_seconds() / 86400, 0.0), 7.0)

    def use_free_bets(self, fixtures: list[Fixture]) -> None:
        c, cfg = self.cfg.commission, self.cfg
        keep = lambda b, l: free_bet_snr(1, b, l, c).locked_profit
        for acc in self.state.accounts.values():  # drop free bets that ran out before a match fitted
            for fb in [f for f in acc.free_bets if f.get("expires", "9999") < self.now.date().isoformat()]:
                acc.free_bets.remove(fb)
                self.notes.append(f"Free bet £{fb['amount']:.0f} at {acc.name} expired unused ({fb['expires']})")
        # Only free bets with a usable match this run take a share of the cash.
        waiting = [(acc, fb) for acc in self.state.accounts.values() for fb in acc.free_bets
                   if self._best(acc.name, fixtures, cfg.free_bet_odds, keep) is not None]
        for i, (acc, fb) in enumerate(waiting):
            liability = lambda b, l, amt=fb["amount"]: free_bet_snr(amt, b, l, c).liability
            pick = None
            if cfg.share_cash_across_free_bets:
                share = self.state.cash / (len(waiting) - i)
                pick = self._best(acc.name, fixtures, cfg.free_bet_odds, keep,
                                  fits=lambda b, l: liability(b, l) <= share)
                if pick is None:  # nothing fits the share: the smallest lay that fits, to leave cash for the rest
                    pick = self._best(acc.name, fixtures, cfg.free_bet_odds,
                                      lambda b, l: -liability(b, l),
                                      fits=lambda b, l: liability(b, l) <= self.state.cash)
            else:
                pick = self._best(acc.name, fixtures, cfg.free_bet_odds, keep,
                                  fits=lambda b, l: liability(b, l) <= self.state.cash)
            if pick is None:
                continue
            _, fx, sel, back, lay = pick
            h = free_bet_snr(fb["amount"], back, lay, c)
            if self._book(f"{fb['kind']}_free_bet", acc.name, fx, sel, back, lay, h, True):
                acc.free_bets.remove(fb)

    def take_offers(self, fixtures: list[Fixture]) -> None:
        c, cfg = self.cfg.commission, self.cfg
        offers = []
        priced = {b for fx in fixtures for b in fx.back}
        todo = [a for a in self.state.accounts.values()
                if not a.signup_done and a.name in priced
                and (cfg.offers is None or a.name in cfg.offers)]
        week_ago = (self.now - timedelta(days=7)).isoformat()[:16]
        recent = sum(b.kind == "signup_qualifier" and b.created >= week_ago for b in self.state.bets)
        allowed = max(0, min(cfg.signups_per_run, cfg.signups_per_week - recent))
        for a in todo[:allowed]:
            stake = cfg.offers[a.name].qual_stake if cfg.offers else cfg.signup_qualifying_stake
            offers.append(("signup_qualifier", a, stake, cfg.hazard_per_signup))
        # Chance of at least one reload since the last run, at a fixed daily rate.
        p_reload = 1 - (1 - cfg.reload_prob_per_day) ** self._days_since_last_run()
        for a in self.state.accounts.values():
            if a.signup_done and not a.restricted and self._chance(a.name, "reload") < p_reload:
                offers.append(("reload_qualifier", a, cfg.reload_qualifying_stake, cfg.hazard_per_reload))
        for kind, acc, stake, hazard in offers:
            lo, hi = cfg.qualifying_odds
            if cfg.offers and acc.name in cfg.offers:
                lo = max(lo, cfg.offers[acc.name].qual_min_odds)
            pick = self._best(acc.name, fixtures, (lo, hi),
                              lambda b, l: hedge(1, b, l, c).locked_profit)
            if pick is None:
                self.notes.append(f"No suitable match for {kind} at {acc.name}")
                continue
            _, fx, sel, back, lay = pick
            if self._book(kind, acc.name, fx, sel, back, lay, hedge(stake, back, lay, c), False):
                if kind.startswith("signup"):
                    acc.signup_done = True
                else:
                    acc.reloads += 1
                if self._chance(acc.name, kind, "restrict") < hazard:
                    acc.restricted = True
                    self.notes.append(f"Assumed restriction: {acc.name} now gubbed (no more reloads)")

    @property
    def phase_over(self) -> bool:
        end = self.cfg.phase_end
        return end is not None and self.now.date() > date.fromisoformat(end)

    def run(self, fixtures: list[Fixture], results: dict[tuple, str]) -> None:
        self.settle(results)
        self.use_free_bets(fixtures)
        if not self.phase_over:
            self.take_offers(fixtures)
        self.state.runs += 1
        self.state.log.append(
            f"{self.now.isoformat()[:16]} run {self.state.runs}: settled "
            f"{len(self.settled_now)}, placed {len(self.picks)}, equity £{self.state.equity:.2f}")


# -- reporting --------------------------------------------------------------

def _sel(b: PaperBet) -> str:
    return {"H": b.home, "A": b.away, "D": "Draw"}[b.selection]


def report(state: State, cfg: AgentConfig, agent: Agent | None = None) -> str:
    settled = [b for b in state.bets if b.status == "settled"]
    open_ = [b for b in state.bets if b.status == "open"]
    pnl = sum(b.pnl for b in settled)
    lines = [
        "# Paper matched-betting agent",
        "",
        "Pretend money only. Real prices and results from football-data.co.uk; "
        + ("offers are real UK sign-ups checked 21 Dec 2026 (no assumed reloads or restrictions). "
           if cfg.offers else "offers and account restrictions are assumed. ") +
        "Prices are football-data's "
        "Tuesday/Friday snapshot, so on other days they can be up to 4 days old: "
        "real prices will have moved.",
        "",
        f"- Started with: £{cfg.start_bankroll:.2f}",
        f"- Equity now: **£{state.equity:.2f}** (free cash £{state.cash:.2f}, "
        f"tied up in open bets £{state.reserved:.2f})",
        f"- Settled profit: £{pnl:.2f} from {len(settled)} bets; runs so far: {state.runs}",
        f"- Sign-ups done: {sum(a.signup_done for a in state.accounts.values())} of "
        f"{len(state.accounts)}; accounts assumed restricted: "
        f"{sum(a.restricted for a in state.accounts.values())}",
        f"- Phase: new offers until {cfg.phase_end}; after that only earned free bets and settling"
        if cfg.phase_end else "- Phase: no end date (runs while real offers last)",
        f"- Free bets waiting for a match: "
        f"{sum(len(a.free_bets) for a in state.accounts.values())}",
        "",
    ]
    if settled:
        # Hedged bets should pay what was locked in; any gap is slippage or a booking error.
        gaps = [b.pnl - b.expected for b in settled]
        lines += ["## Quant checks", "",
                  f"- Locked in at placement: £{sum(b.expected for b in settled):.2f}; "
                  f"realised: £{pnl:.2f} (gap £{sum(gaps):.2f}"
                  + (f", t = {quant.t_stat(gaps):.1f}" if len(gaps) >= 5 and len(set(gaps)) > 1 else "")
                  + ")",
                  f"- Profit per £1 of capital tied up, all settled bets: {pnl / max(sum(b.capital for b in settled), 1e-9):.2%} "
                  f"(cash is the binding limit with £{cfg.start_bankroll:.0f})", ""]
    if agent and agent.settled_now:
        lines += ["## Settled this run", "", "| Bet | Match | Pick | Result | P&L |", "|---|---|---|---|---|"]
        for b in agent.settled_now:
            lines.append(f"| {b.kind} at {b.bookmaker} | {b.home} v {b.away} | {_sel(b)} | "
                         f"{b.result} | £{b.pnl:.2f} |")
        lines.append("")
    if agent and agent.picks:
        lines += ["## New paper bets this run", "",
                  f"| Bet | Match (UK kick-off) | Back | Lay ({'Betfair' if cfg.commission >= 0.05 else 'Smarkets'} "
                  f"{cfg.commission:.0%}, at Betfair price) | Locked in |",
                  "|---|---|---|---|---|"]
        for b in agent.picks:
            fb = " free bet" if b.free_bet else ""
            lines.append(f"| {b.kind} | {b.home} v {b.away} ({b.kickoff}) | £{b.back_stake:.2f}{fb} on "
                         f"{_sel(b)} at {b.back_odds} with {b.bookmaker} | £{b.lay_stake:.2f} at "
                         f"{b.lay_odds} | £{b.expected:.2f} |")
        lines.append("")
    if open_:
        lines += [f"## Open bets ({len(open_)})", ""]
        for b in open_:
            lines.append(f"- #{b.bet_id} {b.kind} at {b.bookmaker}: {b.home} v {b.away} "
                         f"({b.kickoff}), {_sel(b)}, locked £{b.expected:.2f}")
        lines.append("")
    if agent and agent.notes:
        lines += ["## Notes", ""] + [f"- {n}" for n in agent.notes] + [""]
    return "\n".join(lines)


def _locked(b: PaperBet, back: float, lay: float, c: float) -> float:
    if b.free_bet:
        return free_bet_snr(b.back_stake, back, lay, c).locked_profit
    return hedge(b.back_stake, back, lay, c).locked_profit


def worst_odds(b: PaperBet, cfg: AgentConfig) -> tuple[float, float, float]:
    """The worst prices at which a pick still works: (lowest back odds with the planned
    lay, highest lay odds with the planned back, the floor it must lock in). The floor is
    the planned locked-in amount less copy_slack_frac of the stake."""
    c = b.commission
    floor = round(b.expected - cfg.copy_slack_frac * b.back_stake, 2)
    lo_back = b.back_odds
    while True:
        nxt = move_ticks(lo_back, -1)
        if nxt >= lo_back or nxt < 1.01 or _locked(b, nxt, b.lay_odds, c) < floor:
            break
        lo_back = nxt
    if cfg.offers and not b.free_bet and b.bookmaker in cfg.offers:
        lo_back = max(lo_back, cfg.offers[b.bookmaker].qual_min_odds)
    hi_lay = b.lay_odds
    while True:
        nxt = move_ticks(hi_lay, 1)
        if nxt <= hi_lay or _locked(b, b.back_odds, nxt, c) < floor:
            break
        hi_lay = nxt
    return lo_back, hi_lay, floor


def copy_sheet(state: State, cfg: AgentConfig, prices_from: str) -> str:
    """Instructions a person could follow to copy the open paper picks by hand."""
    open_ = [b for b in state.bets if b.status == "open"]
    L = ["# Trial picks: how to copy them by hand", "",
         "**Paper trial, 22 Dec 2026 to 5 Jan 2027. Nothing here is a real bet.** Prices come from "
         f"football-data.co.uk's twice-weekly snapshot ({prices_from}), so they will have moved. "
         "Each pick only works within the limits below: check both live prices first, and skip it if either is outside.",
         "",
         "For every pick: 1) read the offer terms on the bookmaker's own site; 2) check the Smarkets lay price is at or "
         "under the max and has enough money waiting; 3) **place the lay first**, then the back straight away; "
         "4) recompute the lay stake from the live prices with the formula shown.", ""]
    if not open_:
        return "\n".join(L + ["No open picks right now.", ""])
    L += ["| # | Match (UK kick-off) | Bookmaker bet | Back odds at least | Smarkets lay | Lay odds at most | Locks in (planned) | Worst case |",
          "|---|---|---|---|---|---|---|---|"]
    for b in open_:
        lo_back, hi_lay, floor = worst_odds(b, cfg)
        kind = "free bet (stake not returned)" if b.free_bet else "qualifying bet"
        L.append(f"| {b.bet_id} | {b.home} v {b.away} ({b.kickoff}) | £{b.back_stake:.2f} {kind} on {_sel(b)} at "
                 f"{b.bookmaker}, planned {b.back_odds} | {lo_back} | £{b.lay_stake:.2f} on {_sel(b)} at {b.lay_odds} | "
                 f"{hi_lay} | £{b.expected:.2f} | £{floor:.2f} |")
    c = cfg.commission
    L += ["", f"Lay stake formula (commission {c:.0%}): qualifying bet = back stake x back odds / (lay odds - {c}); "
          f"free bet = free bet x (back odds - 1) / (lay odds - {c}).", ""]
    if cfg.offers:
        L += ["## Offer terms used (checked 21 Dec 2026 on comparison sites; confirm on the bookmaker's site)", ""]
        for name in sorted({b.bookmaker for b in open_} & set(cfg.offers)):
            o = cfg.offers[name]
            extra = f" Unverified: {'; '.join(o.unverified)}." if o.unverified else ""
            L.append(f"- **{name}**: {o.terms}{extra}")
        L.append("")
    return "\n".join(L)


def demo(start: date, weeks: int, state_dir: Path, fetch=_fetch_csv) -> str:
    """Replay the agent over past weeks of this season: at each Tuesday and
    Friday 7:23 PM it sees only matches due in the next few days (with the
    pre-match prices football-data.co.uk recorded) and only results already
    played. A fresh £100 paper bankroll; the real agent's state is untouched."""
    cfg = AgentConfig()
    rows: list[dict] = []
    for div in cfg.leagues:
        try:
            got = fetch(RESULTS_URL.format(season=season_code(start), div=div))
        except Exception:
            continue
        for r in got:
            r["Div"] = div
        rows.extend(got)
    results = {}
    for r in rows:
        if r.get("FTR") in OUTCOMES and r.get("Date"):
            results[(_key(div=r["Div"], d=_parse_date(r["Date"]).isoformat(),
                          home=r["HomeTeam"], away=r["AwayTeam"]))] = (_parse_date(r["Date"]), r["FTR"])
    state = State.new(cfg)
    runs = []
    day = start
    while day < start + timedelta(weeks=weeks):
        if day.weekday() in (1, 4):
            now = datetime(day.year, day.month, day.day, 19, 23, tzinfo=UK_TZ)
            horizon = day + timedelta(days=4)
            upcoming = [r for r in rows if r.get("Date")
                        and day <= _parse_date(r["Date"]) <= horizon]
            known = {k: v for k, (d, v) in results.items() if d < day}
            agent = Agent(cfg, state, random.Random(f"demo-{day}"), now)
            agent.run(parse_fixtures(upcoming, cfg, now), known)
            runs.append(report(state, cfg, agent).split("## Open bets")[0]
                        .replace("# Paper matched-betting agent", f"# Run {state.runs}: {day:%a %d %b}"))
        day += timedelta(days=1)
    state.save(state_dir / "state.json")
    return "\n\n".join(runs)


RETURNS_FIELDS = ["run", "ran_at", "settled_this_run", "pnl_this_run", "placed_this_run",
                  "locked_in_placed", "cumulative_pnl", "cumulative_return_pct", "equity",
                  "free_cash", "open_exposure", "open_bets", "signups_done", "restricted"]


def returns_row(state: State, cfg: AgentConfig, agent: Agent) -> dict:
    settled_pnl = sum(b.pnl for b in state.bets if b.status == "settled")
    return {
        "run": state.runs, "ran_at": agent.now.isoformat()[:16],
        "settled_this_run": len(agent.settled_now),
        "pnl_this_run": round(sum(b.pnl for b in agent.settled_now), 2),
        "placed_this_run": len(agent.picks),
        "locked_in_placed": round(sum(b.expected for b in agent.picks), 2),
        "cumulative_pnl": round(settled_pnl, 2),
        "cumulative_return_pct": round(100 * settled_pnl / cfg.start_bankroll, 2),
        "equity": round(state.equity, 2), "free_cash": round(state.cash, 2),
        "open_exposure": round(state.reserved, 2),
        "open_bets": sum(b.status == "open" for b in state.bets),
        "signups_done": sum(a.signup_done for a in state.accounts.values()),
        "restricted": sum(a.restricted for a in state.accounts.values()),
    }


def append_returns(path: Path, row: dict) -> list[dict]:
    rows = []
    if path.exists():
        rows = list(csv.DictReader(path.open()))
    rows.append({k: str(v) for k, v in row.items()})
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=RETURNS_FIELDS)
        w.writeheader()
        w.writerows(rows)
    return rows


def returns_table(rows: list[dict], last: int = 12) -> str:
    out = ["## Returns ledger", "",
           "| Run | When (UTC) | Settled P&L | New bets (locked in) | Cumulative P&L | Return | Equity | Open exposure |",
           "|---|---|---|---|---|---|---|---|"]
    for r in rows[-last:]:
        out.append(f"| {r['run']} | {r['ran_at'].replace('T', ' ')} | £{float(r['pnl_this_run']):.2f} "
                   f"({r['settled_this_run']}) | {r['placed_this_run']} (£{float(r['locked_in_placed']):.2f}) | "
                   f"£{float(r['cumulative_pnl']):.2f} | {float(r['cumulative_return_pct']):.1f}% | "
                   f"£{float(r['equity']):.2f} | £{float(r['open_exposure']):.2f} |")
    return "\n".join(out) + "\n"


def main(argv=None) -> None:
    p = argparse.ArgumentParser(description="Paper matched-betting agent")
    p.add_argument("command", choices=["run", "report", "demo"])
    p.add_argument("--start", help="demo: first day, e.g. 2026-11-03")
    p.add_argument("--weeks", type=int, default=6, help="demo: how many weeks to replay")
    p.add_argument("--profile", choices=sorted(PROFILES), default="smarkets",
                   help="which paper agent: smarkets (main, 2%%) or betfair (parallel, 5%%)")
    p.add_argument("--state-dir", type=Path, default=None, help="override the profile's state folder")
    p.add_argument("--fixtures", type=Path, help="local fixtures.csv instead of downloading")
    p.add_argument("--now", help="pretend the time is this ISO datetime (testing)")
    a = p.parse_args(argv)
    prof = PROFILES[a.profile]
    if a.state_dir is None:  # never let a demo touch a live agent's state
        a.state_dir = (STATE_DIR.parent / f"demo_state_{a.profile}" if a.command == "demo"
                       else prof["state_dir"])
    if a.command == "demo":
        live = {Path(v["state_dir"]).resolve() for v in PROFILES.values()}
        if a.state_dir.resolve() in live:
            p.error(f"demo would overwrite a live agent's state in {a.state_dir}; pick another --state-dir")
    cfg = trial_config(prof["commission"]) if prof.get("trial") else AgentConfig(commission=prof["commission"])
    path = a.state_dir / "state.json"
    state = State.load(path, cfg)
    if a.command == "demo":
        start = date.fromisoformat(a.start) if a.start else date.today() - timedelta(weeks=a.weeks)
        text = demo(start, a.weeks, a.state_dir)
        (a.state_dir).mkdir(parents=True, exist_ok=True)
        (a.state_dir / "DEMO.md").write_text(text + "\n")
        print(text)
        return
    if a.command == "report":
        print(report(state, cfg))
        return
    now = datetime.fromisoformat(a.now) if a.now else datetime.now(timezone.utc)
    if now.tzinfo is None:  # a bare --now is UTC; one with an offset keeps it
        now = now.replace(tzinfo=timezone.utc)
    if a.fixtures:
        text = _decode(a.fixtures.read_bytes())
        fx_rows = list(csv.DictReader(io.StringIO(text)))
    else:
        fx_rows = _fetch_csv(FIXTURES_URL)
    fixtures = parse_fixtures(fx_rows, cfg, now)
    divs = {b.div for b in state.bets if b.status == "open"}
    results = load_results(divs, now.date()) if divs else {}
    agent = Agent(cfg, state, random.Random(f"{now.date()}-{state.runs}"), now)
    agent.run(fixtures, results)
    state.save(path)
    rows = append_returns(a.state_dir / "returns.csv", returns_row(state, cfg, agent))
    text = report(state, cfg, agent) + "\n" + returns_table(rows)
    (a.state_dir / "REPORT.md").write_text(text + "\n")
    if cfg.offers:
        stamp = (f"local file {a.fixtures.name}" if a.fixtures else f"downloaded {now:%a %d %b %H:%M} UTC")
        (a.state_dir / "COPY.md").write_text(copy_sheet(state, cfg, stamp) + "\n")
    with open(a.state_dir / "bets.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(asdict(state.bets[0]).keys()) if state.bets else ["bet_id"])
        w.writeheader()
        for b in state.bets:
            w.writerow(asdict(b))
    print(text)
    print(f"\n{len(fixtures)} usable upcoming fixtures.")


if __name__ == "__main__":
    main()
