"""Live prices from The Odds API (https://the-odds-api.com), read-only.

One request per sport for the UK region's head-to-head market costs 1 credit;
the free tier gives 500 credits a month. For exchanges (Betfair, Matchbook,
Smarkets) the API adds an `h2h_lay` market with lay prices. It gives no
liquidity unless the plan returns `bet_limit`, so fills are unknown and
arbs found here are an upper bound.

The key is read from the ODDS_API_KEY environment variable, or added by the
network proxy when saved as a network secret for api.the-odds-api.com.
"""

from __future__ import annotations

import json
import os
import urllib.parse
import urllib.request
from datetime import datetime, timezone

from ..models import Event, Quote, Venue, VenueKind

BASE = "https://api.the-odds-api.com/v4"
UNKNOWN_SIZE = float("inf")

# Commission on net winnings for exchange bookmaker keys we know about.
EXCHANGE_COMMISSION = {
    "betfair_ex_uk": 0.05,
    "betfair_ex_eu": 0.05,
    "betfair": 0.05,
    "smarkets": 0.02,
    "matchbook": 0.02,
    "betdaq": 0.02,
}

DEFAULT_SPORTS = [
    "soccer_epl", "soccer_efl_champ", "soccer_uefa_champs_league",
    "tennis_atp_aus_open_singles", "basketball_nba",
]


class OddsApiError(RuntimeError):
    pass


def _get(path: str, params: dict, api_key: str | None, timeout: float = 20.0):
    query = dict(params)
    if api_key:
        query["apiKey"] = api_key
    url = f"{BASE}{path}?{urllib.parse.urlencode(query)}"
    req = urllib.request.Request(url, headers={"User-Agent": "paperbet/0.1"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = json.load(resp)
            remaining = resp.headers.get("x-requests-remaining")
            return body, remaining
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", "replace")[:300]
        raise OddsApiError(f"{e.code} from The Odds API: {detail}") from None


def parse_events(payload: list[dict], day: int = 0) -> tuple[list[Event], dict[str, Venue]]:
    """Turn an /odds response into Events. Exchanges are bookmakers that
    publish an h2h_lay market or appear in EXCHANGE_COMMISSION."""
    venues: dict[str, Venue] = {}
    events: list[Event] = []
    for raw in payload:
        books = raw.get("bookmakers", [])
        names: list[str] = []
        per_book: dict[str, dict[str, dict[str, tuple[float, float]]]] = {}
        for b in books:
            markets = {m["key"]: m for m in b.get("markets", [])}
            if "h2h" not in markets:
                continue
            key = b["key"]
            is_exch = "h2h_lay" in markets or key in EXCHANGE_COMMISSION
            if key not in venues:
                venues[key] = Venue(
                    key, VenueKind.EXCHANGE if is_exch else VenueKind.BOOKMAKER,
                    EXCHANGE_COMMISSION.get(key, 0.02) if is_exch else 0.0)
            per_book[key] = {}
            for mk in ("h2h", "h2h_lay"):
                for o in markets.get(mk, {}).get("outcomes", []):
                    if o["name"] not in names:
                        names.append(o["name"])
                    size = o.get("bet_limit", UNKNOWN_SIZE)
                    per_book[key].setdefault(o["name"], {})[mk] = (float(o["price"]), size)
        if len(names) < 2:
            continue
        quotes: list[dict[str, Quote]] = []
        for name in names:
            q: dict[str, Quote] = {}
            for key, outs in per_book.items():
                o = outs.get(name, {})
                if "h2h" not in o:
                    continue
                back, back_size = o["h2h"]
                lay, lay_size = o.get("h2h_lay", (None, 0.0))
                q[key] = Quote(back=back, back_size=back_size, lay=lay, lay_size=lay_size)
            quotes.append(q)
        # Rough fair probabilities from the average back price; only used if a
        # paper position is ever settled without a real result.
        inv = []
        for q in quotes:
            prices = [x.back for x in q.values()]
            inv.append(len(prices) / sum(prices) if prices else 0.0)
        total = sum(inv) or 1.0
        events.append(Event(
            event_id=raw.get("id", ""), day=day,
            name=f"{raw.get('home_team', '')} v {raw.get('away_team', '')} "
                 f"({raw.get('sport_key', '')}, {raw.get('commence_time', '')})",
            selections=names, true_probs=[p / total for p in inv], quotes=quotes,
        ))
    return events, venues


class OddsApiFeed:
    def __init__(self, sports: list[str] | None = None, regions: str = "uk",
                 api_key: str | None = None):
        self.sports = sports or DEFAULT_SPORTS
        self.regions = regions
        self.api_key = api_key if api_key is not None else os.environ.get("ODDS_API_KEY")
        self.venues: dict[str, Venue] = {}
        self.credits_remaining: str | None = None

    def snapshot(self) -> list[Event]:
        events: list[Event] = []
        for sport in self.sports:
            payload, remaining = _get(
                f"/sports/{sport}/odds/",
                {"regions": self.regions, "markets": "h2h", "oddsFormat": "decimal",
                 "includeBetLimits": "true"},
                self.api_key)
            self.credits_remaining = remaining
            evs, venues = parse_events(payload)
            events.extend(evs)
            self.venues.update(venues)
        return events

    def events_for_day(self, day: int) -> list[Event]:
        evs = self.snapshot()
        for e in evs:
            e.day = day
        return evs


def now_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
