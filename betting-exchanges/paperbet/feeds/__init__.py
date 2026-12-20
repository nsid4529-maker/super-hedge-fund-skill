"""Market data feeds. A feed yields lists of Event objects, one list per day.

Only the simulated feed exists today. Live feeds (Betfair delayed key,
Smarkets, The Odds API) plug in behind the same interface once network access
and API keys are in place.
"""

from __future__ import annotations

from typing import Protocol

from ..models import Event, Venue


class Feed(Protocol):
    venues: dict[str, Venue]

    def events_for_day(self, day: int) -> list[Event]: ...
