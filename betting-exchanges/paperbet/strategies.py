"""Strategies: matched betting, bookmaker-vs-exchange arbs, cross-exchange arbs.

Each strategy looks at the day's prices, decides what to bet, and books the
bets on the paper ledger through an Executor that models what goes wrong in
practice: stale prices, the second leg slipping, and bookmakers voiding bets.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field

from .accounts import BookmakerAccounts
from .ledger import InsufficientFunds, Ledger
from .models import Event, Venue
from .odds import equal_lay_stake, free_bet_snr, hedge, move_ticks
from .quant import arb_ev, weighted_mid_prob


@dataclass
class ExecConfig:
    # Chance an arb seen in the data has gone by the time we act. A free
    # Betfair delayed key is 1-180 s behind, so most arbs will have gone.
    stale_prob_delayed: float = 0.6
    stale_prob_live: float = 0.25
    data_mode: str = "delayed"          # "delayed" or "live"
    slip_prob: float = 0.3              # second leg fills at a worse price
    max_slip_ticks: int = 2
    mb_slip_prob: float = 0.1           # matched betting is less time-critical
    palp_prob: float = 0.02             # bookmaker voids an arb back bet
    min_margin: float = 0.005           # ignore arbs under 0.5%
    min_expected_profit: float = 0.20   # ignore arbs worth less than 20p after
                                        # stale prices and voids (quant.arb_ev)
    max_capital_fraction: float = 0.5   # most of free cash one arb can use
    min_exchange_stake: float = 1.0
    min_bookie_stake: float = 2.0
    max_arbs_per_day: int = 10          # one person placing bets by hand

    @property
    def stale_prob(self) -> float:
        return self.stale_prob_live if self.data_mode == "live" else self.stale_prob_delayed


@dataclass
class Stats:
    seen: int = 0
    stale: int = 0
    no_funds: int = 0
    placed: int = 0
    slipped: int = 0
    palped: int = 0


@dataclass
class Offer:
    bookmaker: str
    kind: str              # "signup" or "reload"
    qualifying_stake: float
    free_bet: float
    min_odds: float = 2.0
    qualified_day: int | None = None
    used: bool = False


@dataclass
class MatchedBettingConfig:
    signup_free_bet_range: tuple[float, float] = (10.0, 30.0)
    signup_qualifying_stake: float = 10.0
    max_signups_per_day: int = 2
    reload_prob_per_week: float = 0.6   # chance an open account offers a reload
    reload_qualifying_stake: float = 10.0
    reload_free_bet: float = 5.0
    free_bet_odds_range: tuple[float, float] = (3.0, 10.0)
    qualifying_odds_range: tuple[float, float] = (2.0, 5.0)


class Executor:
    """Turns a planned hedge into ledger bets, applying the fill model."""

    def __init__(self, ledger: Ledger, venues: dict[str, Venue], cfg: ExecConfig,
                 rng: random.Random):
        self.ledger, self.venues, self.cfg, self.rng = ledger, venues, cfg, rng

    def slipped_lay(self, lay_odds: float, prob: float) -> tuple[float, bool]:
        if self.rng.random() < prob:
            return move_ticks(lay_odds, self.rng.randint(1, self.cfg.max_slip_ticks)), True
        return lay_odds, False


def lay_value(lay_odds: float, commission: float) -> float:
    """What a lay keeps per unit of back return: (1 - c) / (L - c).

    A matched bet's profit (qualifier, free bet or arb) rises with this, so it
    ranks exchanges correctly. Ranking by L - c alone does not: a Betfair lay at
    3.0 with 5% (L - c = 2.95) looks better than Smarkets at 3.04 with 2%
    (3.02), but on a £10 qualifier at 3.0 the first loses 34p and the second 26p.
    """
    return (1 - commission) / (lay_odds - commission)


def _best_lay(quotes, venues) -> tuple[str, float, float] | None:
    """Exchange lay that keeps most after commission (highest lay_value)."""
    best, best_v = None, None
    for name, q in quotes.items():
        v = venues[name]
        if not v.is_exchange or q.lay is None:
            continue
        val = lay_value(q.lay, v.commission)
        if best is None or val > best_v:
            best, best_v = (name, q.lay, q.lay_size), val
    return best


class MatchedBetting:
    name = "matched_betting"

    def __init__(self, cfg: MatchedBettingConfig, accounts: BookmakerAccounts,
                 ex: Executor, rng: random.Random):
        self.cfg, self.accounts, self.ex, self.rng = cfg, accounts, ex, rng
        self.offers: list[Offer] = []
        self.stats = Stats()

    def _new_offers(self, day: int) -> list[Offer]:
        out = []
        pending_signups = [a for a in self.accounts.accounts.values() if not a.signup_done
                           and not any(o.bookmaker == a.name and o.kind == "signup" for o in self.offers)]
        for a in pending_signups[: self.cfg.max_signups_per_day]:
            lo, hi = self.cfg.signup_free_bet_range
            fb = round(self.rng.uniform(lo, hi) / 5) * 5
            out.append(Offer(a.name, "signup", self.cfg.signup_qualifying_stake, fb))
        daily = self.cfg.reload_prob_per_week / 7
        for a in self.accounts.accounts.values():
            if a.signup_done and not a.restricted and self.rng.random() < daily:
                out.append(Offer(a.name, "reload", self.cfg.reload_qualifying_stake,
                                 self.cfg.reload_free_bet))
        return out

    def run_day(self, day: int, events: list[Event]) -> None:
        # 1. Use free bets earned by qualifying bets that settled earlier.
        for o in self.offers:
            if o.qualified_day is not None and o.qualified_day < day and not o.used:
                if self._place_free_bet(o, day, events):
                    o.used = True
        # 2. Take today's new offers (qualifying bets).
        for o in self._new_offers(day):
            if self._place_qualifier(o, day, events):
                self.offers.append(o)
                if o.kind == "signup":
                    self.accounts.record_signup(o.bookmaker, day)
                else:
                    self.accounts.record_reload(o.bookmaker, day)

    def _candidates(self, bookie: str, events: list[Event], odds_range, scorer):
        lo, hi = odds_range
        best = None
        for ev in events:
            for i, q in enumerate(ev.quotes):
                if bookie not in q:
                    continue
                back = q[bookie].back
                if not lo <= back <= hi:
                    continue
                lay = _best_lay(q, self.ex.venues)
                if lay is None:
                    continue
                score = scorer(back, lay)
                if best is None or score > best[0]:
                    best = (score, ev, i, back, lay)
        return best

    def _place_qualifier(self, o: Offer, day: int, events: list[Event]) -> bool:
        venues = self.ex.venues
        pick = self._candidates(
            o.bookmaker, events, (max(o.min_odds, self.cfg.qualifying_odds_range[0]),
                                  self.cfg.qualifying_odds_range[1]),
            lambda b, lay: hedge(1.0, b, lay[1], venues[lay[0]].commission).locked_profit)
        if pick is None:
            return False
        _, ev, sel, back, (exch, lay_odds, lay_size) = pick
        self.stats.seen += 1
        lay_odds, slipped = self.ex.slipped_lay(lay_odds, self.ex.cfg.mb_slip_prob)
        h = hedge(o.qualifying_stake, back, lay_odds, venues[exch].commission)
        if h.lay_stake > lay_size or h.capital_needed > self.ex.ledger.cash:
            self.stats.no_funds += 1
            return False
        t = self.ex.ledger.new_trade(self.name, day, ev.event_id,
                                     f"{o.kind} qualifier {o.bookmaker}", h.locked_profit)
        self.ex.ledger.place(t, sel, o.bookmaker, "back", h.back_stake, back)
        self.ex.ledger.place(t, sel, exch, "lay", h.lay_stake, lay_odds)
        o.qualified_day = day
        self.stats.placed += 1
        self.stats.slipped += slipped
        return True

    def _place_free_bet(self, o: Offer, day: int, events: list[Event]) -> bool:
        venues = self.ex.venues
        pick = self._candidates(
            o.bookmaker, events, self.cfg.free_bet_odds_range,
            lambda b, lay: free_bet_snr(1.0, b, lay[1], venues[lay[0]].commission).locked_profit)
        if pick is None:
            return False
        _, ev, sel, back, (exch, lay_odds, lay_size) = pick
        self.stats.seen += 1
        lay_odds, slipped = self.ex.slipped_lay(lay_odds, self.ex.cfg.mb_slip_prob)
        h = free_bet_snr(o.free_bet, back, lay_odds, venues[exch].commission)
        if h.lay_stake > lay_size or h.capital_needed > self.ex.ledger.cash:
            self.stats.no_funds += 1
            return False
        t = self.ex.ledger.new_trade(self.name, day, ev.event_id,
                                     f"{o.kind} free bet {o.bookmaker}", h.locked_profit)
        self.ex.ledger.place(t, sel, o.bookmaker, "back", h.back_stake, back, free_bet=True)
        self.ex.ledger.place(t, sel, exch, "lay", h.lay_stake, lay_odds)
        self.stats.placed += 1
        self.stats.slipped += slipped
        return True


class _ArbBase:
    name = "arb"

    def __init__(self, ex: Executor, rng: random.Random):
        self.ex, self.rng = ex, rng
        self.stats = Stats()

    def _size(self, back_odds, lay_odds, lay_c, back_c, back_limit, lay_size) -> float:
        unit = hedge(1.0, back_odds, lay_odds, lay_c, back_c)
        budget = self.ex.ledger.cash * self.ex.cfg.max_capital_fraction
        stake = min(back_limit, budget / unit.capital_needed, lay_size / unit.lay_stake)
        return int(stake * 100) / 100

    def _execute(self, day, ev, sel, back_venue, back_odds, back_stake,
                 lay_venue, lay_odds, margin, bookie: bool) -> None:
        cfg, ledger, venues = self.ex.cfg, self.ex.ledger, self.ex.venues
        self.stats.seen += 1
        if self.rng.random() < cfg.stale_prob:
            self.stats.stale += 1
            return
        lay_c, back_c = venues[lay_venue].commission, venues[back_venue].commission
        actual_lay, slipped = self.ex.slipped_lay(lay_odds, cfg.slip_prob)
        lay_stake = equal_lay_stake(back_stake, back_odds, actual_lay, lay_c, back_c)
        planned = hedge(back_stake, back_odds, lay_odds, lay_c, back_c)
        if planned.back_stake + lay_stake * (actual_lay - 1) > ledger.cash:
            self.stats.no_funds += 1
            return
        t = ledger.new_trade(self.name, day, ev.event_id,
                             f"back {back_venue} {back_odds} / lay {lay_venue} {lay_odds}"
                             f" ({margin:.2%})", planned.locked_profit)
        try:
            back_bet = ledger.place(t, sel, back_venue, "back", back_stake, back_odds)
            ledger.place(t, sel, lay_venue, "lay", lay_stake, actual_lay)
        except InsufficientFunds:
            self.stats.no_funds += 1
            return
        self.stats.placed += 1
        self.stats.slipped += slipped
        if bookie and self.rng.random() < cfg.palp_prob:
            ledger.void(back_bet)   # lay leg is now an open, unhedged position
            self.stats.palped += 1


class BookieArb(_ArbBase):
    name = "bookie_arb"

    def __init__(self, accounts: BookmakerAccounts, ex: Executor, rng: random.Random):
        super().__init__(ex, rng)
        self.accounts = accounts

    def run_day(self, day: int, events: list[Event]) -> None:
        venues, cfg = self.ex.venues, self.ex.cfg
        opps = []
        for ev in events:
            for sel, q in enumerate(ev.quotes):
                lay = _best_lay(q, venues)
                if lay is None:
                    continue
                exch, lay_odds, lay_size = lay
                c = venues[exch].commission
                for name, quote in q.items():
                    if venues[name].is_exchange:
                        continue
                    m = hedge(1.0, quote.back, lay_odds, c).locked_profit
                    if m >= cfg.min_margin:
                        opps.append((m, ev, sel, name, quote.back, exch, lay_odds, lay_size))
        opps.sort(key=lambda o: o[0], reverse=True)
        used = set()
        for m, ev, sel, bookie, back, exch, lay_odds, lay_size in opps:
            if len(used) >= cfg.max_arbs_per_day:
                break
            if (ev.event_id, sel) in used:
                continue
            limit = self.accounts.max_stake(bookie)
            c = venues[exch].commission
            stake = self._size(back, lay_odds, c, 0.0, limit, lay_size)
            if stake < cfg.min_bookie_stake:
                continue
            # Expected value, not the headline margin: most arbs are gone by
            # the time we act, and a voided back bet leaves the lay naked.
            xq = ev.quotes[sel][exch]
            p_win = weighted_mid_prob(xq.back, xq.lay, xq.back_size, xq.lay_size)
            value, _ = arb_ev(m, stake, cfg.stale_prob, cfg.palp_prob,
                              equal_lay_stake(stake, back, lay_odds, c), lay_odds, p_win, c)
            if value < cfg.min_expected_profit:
                continue
            used.add((ev.event_id, sel))
            before = self.stats.placed
            self._execute(day, ev, sel, bookie, back, stake, exch, lay_odds, m, bookie=True)
            if self.stats.placed > before:
                self.accounts.record_arb(bookie, day)


class CrossExchangeArb(_ArbBase):
    name = "cross_exchange_arb"

    def run_day(self, day: int, events: list[Event]) -> None:
        venues, cfg = self.ex.venues, self.ex.cfg
        exch = [n for n, v in venues.items() if v.is_exchange]
        opps = []
        for ev in events:
            for sel, q in enumerate(ev.quotes):
                for x in exch:
                    for y in exch:
                        if x == y or q[y].lay is None:
                            continue
                        m = hedge(1.0, q[x].back, q[y].lay, venues[y].commission,
                                  venues[x].commission).locked_profit
                        if m >= cfg.min_margin:
                            opps.append((m, ev, sel, x, q[x].back, q[x].back_size,
                                         y, q[y].lay, q[y].lay_size))
        opps.sort(key=lambda o: o[0], reverse=True)
        used = set()
        for m, ev, sel, x, back, back_size, y, lay, lay_size in opps:
            if len(used) >= cfg.max_arbs_per_day:
                break
            if (ev.event_id, sel) in used:
                continue
            stake = self._size(back, lay, venues[y].commission, venues[x].commission,
                               back_size, lay_size)
            if (stake < cfg.min_exchange_stake
                    or (1 - cfg.stale_prob) * stake * m < cfg.min_expected_profit):
                continue
            used.add((ev.event_id, sel))
            self._execute(day, ev, sel, x, back, stake, y, lay, m, bookie=False)
