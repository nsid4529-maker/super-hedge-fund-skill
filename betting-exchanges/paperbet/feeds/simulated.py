"""Synthetic UK exchange and bookmaker prices.

The numbers here are assumptions, not measurements. They are set so that the
liquid exchange (Betfair) is close to fair and tight, smaller exchanges are
noisier and thinner, and bookmakers price with a 4-8% margin plus noise, which
occasionally pushes one bookmaker's back price above the exchange lay price.
Replace with a live feed to get real answers.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field

from ..models import Event, Quote, Venue, VenueKind
from ..odds import move_ticks, snap_to_tick

DEFAULT_EXCHANGES = {
    "Betfair": 0.05,
    "Smarkets": 0.02,
    "Betdaq": 0.02,
    "Matchbook": 0.02,
}

DEFAULT_BOOKMAKERS = [
    "Bookie A", "Bookie B", "Bookie C", "Bookie D", "Bookie E", "Bookie F",
    "Bookie G", "Bookie H", "Bookie I", "Bookie J", "Bookie K", "Bookie L",
]


@dataclass
class SimMarketConfig:
    events_per_day: int = 200
    three_way_share: float = 0.7          # football-style 1X2 vs 2-way markets
    betfair_fair_noise: float = 0.01      # how far Betfair mid sits from true odds
    betfair_two_tick_share: float = 0.2   # share of markets with a 2-tick spread
    betfair_size_median: float = 250.0
    small_exch_mid_noise: float = 0.008   # other exchanges vs Betfair mid
    small_exch_size_median: float = 40.0
    small_exch_max_spread_ticks: int = 4
    bookie_margin_range: tuple[float, float] = (0.04, 0.08)
    bookie_price_noise: float = 0.022
    bookie_max_stake_range: tuple[float, float] = (50.0, 500.0)
    exchanges: dict[str, float] = field(default_factory=lambda: dict(DEFAULT_EXCHANGES))
    bookmakers: list[str] = field(default_factory=lambda: list(DEFAULT_BOOKMAKERS))


class SimulatedFeed:
    def __init__(self, config: SimMarketConfig | None = None, seed: int = 0):
        self.config = config or SimMarketConfig()
        self.rng = random.Random(seed)
        self.venues: dict[str, Venue] = {
            n: Venue(n, VenueKind.EXCHANGE, c) for n, c in self.config.exchanges.items()
        }
        for b in self.config.bookmakers:
            self.venues[b] = Venue(b, VenueKind.BOOKMAKER, 0.0)
        lo, hi = self.config.bookie_margin_range
        self.bookie_margin = {b: self.rng.uniform(lo, hi) for b in self.config.bookmakers}
        slo, shi = self.config.bookie_max_stake_range
        self.bookie_max_stake = {b: self.rng.uniform(slo, shi) for b in self.config.bookmakers}

    # -- helpers ---------------------------------------------------------
    def _size(self, median: float) -> float:
        return round(median * math.exp(self.rng.gauss(0, 0.8)), 2)

    def _probs(self, n: int) -> list[float]:
        if n == 3:
            alphas = [3.0, 1.8, 2.5]
        else:
            alphas = [2.5, 2.5]
        draws = [self.rng.gammavariate(a, 1.0) for a in alphas]
        total = sum(draws)
        probs = [d / total for d in draws]
        # keep odds within a sensible 1.15 - 15.0 band
        probs = [min(max(p, 1 / 15.0), 1 / 1.15) for p in probs]
        total = sum(probs)
        return [p / total for p in probs]

    def _exchange_quote(self, mid: float, spread_ticks: int, size_median: float) -> Quote:
        back = snap_to_tick(mid, "down")
        lay = move_ticks(back, spread_ticks)
        return Quote(back=back, back_size=self._size(size_median),
                     lay=lay, lay_size=self._size(size_median))

    # -- feed interface ----------------------------------------------------
    def events_for_day(self, day: int) -> list[Event]:
        cfg = self.config
        events = []
        for i in range(cfg.events_per_day):
            three_way = self.rng.random() < cfg.three_way_share
            sels = ["Home", "Draw", "Away"] if three_way else ["Player 1", "Player 2"]
            probs = self._probs(len(sels))
            quotes: list[dict[str, Quote]] = []
            for p in probs:
                fair = 1.0 / p
                bf_mid = fair * math.exp(self.rng.gauss(0, cfg.betfair_fair_noise))
                q: dict[str, Quote] = {}
                bf_spread = 2 if self.rng.random() < cfg.betfair_two_tick_share else 1
                q["Betfair"] = self._exchange_quote(bf_mid, bf_spread, cfg.betfair_size_median)
                for ex in cfg.exchanges:
                    if ex == "Betfair":
                        continue
                    mid = bf_mid * math.exp(self.rng.gauss(0, cfg.small_exch_mid_noise))
                    spread = self.rng.randint(1, cfg.small_exch_max_spread_ticks)
                    q[ex] = self._exchange_quote(mid, spread, cfg.small_exch_size_median)
                for b in cfg.bookmakers:
                    price = fair / (1 + self.bookie_margin[b])
                    price *= math.exp(self.rng.gauss(0, cfg.bookie_price_noise))
                    price = max(1.01, math.floor(price * 100) / 100)
                    q[b] = Quote(back=price, back_size=self.bookie_max_stake[b])
                quotes.append(q)
            events.append(Event(
                event_id=f"d{day}-e{i}", day=day,
                name=f"Sim event {day}.{i}", selections=sels,
                true_probs=probs, quotes=quotes,
            ))
        return events
