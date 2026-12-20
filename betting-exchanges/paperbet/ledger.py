"""Paper ledger: pretend cash, open bets, settlement and exchange commission.

Simplifications (documented so nobody mistakes this for real accounting):
- One pooled bankroll. In reality money sits in separate bookmaker and
  exchange accounts and moving it takes time.
- Capital is reserved when a bet is placed (back stake, or lay liability) and
  released at settlement, which happens at the end of the same day.
- Exchange commission is charged per exchange per event on positive net
  winnings, then shared between the trades that bet in that market.
"""

from __future__ import annotations

import itertools
from collections import defaultdict
from dataclasses import dataclass, field

from .models import Event, Venue


@dataclass
class Bet:
    bet_id: int
    trade_id: int
    day: int
    event_id: str
    selection: int
    venue: str
    side: str            # "back" or "lay"
    stake: float
    odds: float
    free_bet: bool = False
    void: bool = False   # bookmaker cancelled it (a "palp")
    gross_pnl: float = 0.0
    commission: float = 0.0

    @property
    def capital(self) -> float:
        if self.void or self.free_bet:
            return 0.0
        return self.stake if self.side == "back" else self.stake * (self.odds - 1)

    def pnl_for(self, winner: int) -> float:
        if self.void:
            return 0.0
        won = winner == self.selection
        if self.side == "back":
            if won:
                return self.stake * (self.odds - 1)
            return 0.0 if self.free_bet else -self.stake
        return -self.stake * (self.odds - 1) if won else self.stake


@dataclass
class Trade:
    trade_id: int
    strategy: str
    day: int
    event_id: str
    note: str
    expected_profit: float
    bets: list[Bet] = field(default_factory=list)
    settled: bool = False

    @property
    def pnl(self) -> float:
        return sum(b.gross_pnl - b.commission for b in self.bets)

    @property
    def commission(self) -> float:
        return sum(b.commission for b in self.bets)


class InsufficientFunds(Exception):
    pass


class Ledger:
    def __init__(self, bankroll: float, venues: dict[str, Venue]):
        self.start_bankroll = bankroll
        self.cash = bankroll          # free cash, not reserved by open bets
        self.venues = venues
        self.trades: list[Trade] = []
        self.open_bets: list[Bet] = []
        self._bet_ids = itertools.count(1)
        self._trade_ids = itertools.count(1)
        self.equity_curve: list[tuple[int, float]] = []

    # -- placing -------------------------------------------------------------
    def new_trade(self, strategy: str, day: int, event_id: str, note: str,
                  expected_profit: float) -> Trade:
        t = Trade(next(self._trade_ids), strategy, day, event_id, note, expected_profit)
        self.trades.append(t)
        return t

    def place(self, trade: Trade, selection: int, venue: str, side: str,
              stake: float, odds: float, free_bet: bool = False) -> Bet:
        bet = Bet(next(self._bet_ids), trade.trade_id, trade.day, trade.event_id,
                  selection, venue, side, round(stake, 2), odds, free_bet)
        if bet.capital > self.cash + 1e-9:
            raise InsufficientFunds(f"need {bet.capital:.2f}, have {self.cash:.2f}")
        self.cash -= bet.capital
        trade.bets.append(bet)
        self.open_bets.append(bet)
        return bet

    def void(self, bet: Bet) -> None:
        """Bookmaker cancels a bet: its stake comes back, it pays nothing."""
        self.cash += bet.capital
        bet.void = True

    # -- settling ------------------------------------------------------------
    def settle(self, events: list[Event]) -> None:
        by_id = {e.event_id: e for e in events}
        trades = {t.trade_id: t for t in self.trades if not t.settled}
        groups: dict[tuple[str, str], list[Bet]] = defaultdict(list)
        still_open = []
        for bet in self.open_bets:
            ev = by_id.get(bet.event_id)
            if ev is None or ev.winner is None:
                still_open.append(bet)
                continue
            bet.gross_pnl = bet.pnl_for(ev.winner)
            self.cash += bet.capital + bet.gross_pnl
            groups[(bet.venue, bet.event_id)].append(bet)
        for (venue, _), bets in groups.items():
            rate = self.venues[venue].commission
            net = sum(b.gross_pnl for b in bets)
            if rate <= 0 or net <= 0:
                continue
            total = rate * net
            winners = [b for b in bets if b.gross_pnl > 0]
            pos = sum(b.gross_pnl for b in winners)
            for b in winners:
                b.commission = total * b.gross_pnl / pos
            self.cash -= total
        self.open_bets = still_open
        open_trades = {b.trade_id for b in still_open}
        for tid, t in trades.items():
            if tid not in open_trades:
                t.settled = True

    def record_equity(self, day: int) -> None:
        reserved = sum(b.capital for b in self.open_bets)
        self.equity_curve.append((day, round(self.cash + reserved, 2)))

    @property
    def equity(self) -> float:
        return self.cash + sum(b.capital for b in self.open_bets)
