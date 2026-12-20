"""Commission-aware betting maths. All odds are decimal odds.

Conventions:
- Back stake S at odds B: win -> +S*(B-1), lose -> -S.
- Lay stake l at odds L: selection loses -> +l, selection wins -> -l*(L-1)
  (the lay "liability").
- Exchange commission c is charged on net winnings in a market, per exchange.
  A bookmaker has commission 0.
"""

from __future__ import annotations

import bisect
from dataclasses import dataclass

# Betfair price ladder: (upper bound of band, increment).
_TICK_BANDS = [
    (2.0, 0.01), (3.0, 0.02), (4.0, 0.05), (6.0, 0.1), (10.0, 0.2),
    (20.0, 0.5), (30.0, 1.0), (50.0, 2.0), (100.0, 5.0), (1000.0, 10.0),
]
MIN_ODDS = 1.01
MAX_ODDS = 1000.0


def _build_ladder() -> list[float]:
    ladder, lower = [], 1.0
    for upper, inc in _TICK_BANDS:
        n = round((upper - lower) / inc)
        ladder.extend(round(lower + i * inc, 2) for i in range(n))
        lower = upper
    ladder.append(MAX_ODDS)
    return [o for o in ladder if o >= MIN_ODDS]


LADDER = _build_ladder()


def snap_to_tick(odds: float, direction: str = "down") -> float:
    """Round odds onto the Betfair ladder. direction is 'down' or 'up'."""
    odds = min(max(odds, MIN_ODDS), MAX_ODDS)
    if direction == "down":
        i = bisect.bisect_right(LADDER, odds + 1e-9) - 1
    else:
        i = bisect.bisect_left(LADDER, odds - 1e-9)
    return LADDER[min(max(i, 0), len(LADDER) - 1)]


def move_ticks(odds: float, n: int) -> float:
    """Move n ticks up (n > 0) or down (n < 0) the ladder, from the nearest
    tick at or below odds."""
    i = LADDER.index(snap_to_tick(odds)) + n
    return LADDER[min(max(i, 0), len(LADDER) - 1)]


@dataclass(frozen=True)
class Hedge:
    """A back bet hedged with a lay bet so both outcomes pay (almost) the same."""

    back_stake: float
    back_odds: float
    back_commission: float
    lay_stake: float
    lay_odds: float
    lay_commission: float

    @property
    def liability(self) -> float:
        return self.lay_stake * (self.lay_odds - 1)

    def pnl_if_wins(self) -> float:
        back = self.back_stake * (self.back_odds - 1) * (1 - self.back_commission)
        return back - self.liability

    def pnl_if_loses(self) -> float:
        return -self.back_stake + self.lay_stake * (1 - self.lay_commission)

    @property
    def locked_profit(self) -> float:
        return min(self.pnl_if_wins(), self.pnl_if_loses())

    @property
    def capital_needed(self) -> float:
        return self.back_stake + self.liability


def equal_lay_stake(back_stake: float, back_odds: float, lay_odds: float,
                    lay_commission: float, back_commission: float = 0.0) -> float:
    """Lay stake that makes profit equal whether the selection wins or loses."""
    gross_back_return = back_stake * ((back_odds - 1) * (1 - back_commission) + 1)
    return gross_back_return / (lay_odds - lay_commission)


def hedge(back_stake: float, back_odds: float, lay_odds: float,
          lay_commission: float, back_commission: float = 0.0) -> Hedge:
    lay = equal_lay_stake(back_stake, back_odds, lay_odds, lay_commission, back_commission)
    return Hedge(back_stake, back_odds, back_commission, lay, lay_odds, lay_commission)


def arb_margin(back_odds: float, lay_odds: float, lay_commission: float,
               back_commission: float = 0.0) -> float:
    """Locked-in profit per 1 unit backed (0.01 = 1%). Negative means no arb."""
    return hedge(1.0, back_odds, lay_odds, lay_commission, back_commission).locked_profit


def free_bet_snr(free_bet: float, back_odds: float, lay_odds: float,
                 lay_commission: float) -> Hedge:
    """Hedge a stake-not-returned free bet. The 'back stake' costs nothing if
    it loses, so pnl_if_loses ignores it and pnl_if_wins pays only winnings."""
    lay = free_bet * (back_odds - 1) / (lay_odds - lay_commission)
    return FreeBetHedge(free_bet, back_odds, 0.0, lay, lay_odds, lay_commission)


@dataclass(frozen=True)
class FreeBetHedge(Hedge):
    def pnl_if_loses(self) -> float:  # free bet stake is not ours to lose
        return self.lay_stake * (1 - self.lay_commission)

    @property
    def capital_needed(self) -> float:
        return self.liability


def free_bet_retention(back_odds: float, lay_odds: float, lay_commission: float) -> float:
    """Share of a stake-not-returned free bet's face value that is locked in."""
    return free_bet_snr(1.0, back_odds, lay_odds, lay_commission).locked_profit
