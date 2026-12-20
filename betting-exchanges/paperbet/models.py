"""Plain data types shared by feeds, strategies and the ledger."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class VenueKind(str, Enum):
    EXCHANGE = "exchange"
    BOOKMAKER = "bookmaker"


@dataclass(frozen=True)
class Venue:
    name: str
    kind: VenueKind
    commission: float = 0.0  # on net market winnings; 0 for bookmakers

    @property
    def is_exchange(self) -> bool:
        return self.kind is VenueKind.EXCHANGE


@dataclass(frozen=True)
class Quote:
    """Best prices at one venue for one selection.

    For a bookmaker, lay is None and back_size is the most it will accept.
    For an exchange, back/lay are the best available prices and the sizes are
    the money waiting at those prices.
    """

    back: float
    back_size: float
    lay: float | None = None
    lay_size: float = 0.0


@dataclass
class Event:
    """One market (e.g. a football match result) with 2+ selections."""

    event_id: str
    day: int
    name: str
    selections: list[str]
    true_probs: list[float]
    # quotes[selection_index][venue_name] -> Quote
    quotes: list[dict[str, Quote]] = field(default_factory=list)
    winner: int | None = None  # set at settlement
    actual_winner: int | None = None  # known result, for historical data
