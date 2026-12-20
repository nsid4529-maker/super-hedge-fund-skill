"""Real historical UK football odds from football-data.co.uk (free, no key).

Each CSV row is one match with 1X2 prices from several bookmakers and from
the Betfair Exchange, all captured at the same time (Friday or Tuesday
afternoon before the match; columns ending in C are closing prices).

Limits, stated plainly:
- Only Betfair Exchange *back* prices are published. The lay price is assumed
  to be `lay_ticks` ticks above (1 tick is typical in Premier League markets,
  wider in lower leagues). No liquidity is published either.
- Some Betfair prices in lower leagues are clearly stale or wrong (e.g. 1.04
  for a 5.0 shot). Rows whose exchange price is more than `max_exchange_gap`
  away from the bookmaker consensus are dropped, because no real lay would be
  available there.
- Betfair Exchange columns only appear from the 2024/25 season.
- Pinnacle and 1xBet are left out: neither takes UK customers.
"""

from __future__ import annotations

import csv
import io
import urllib.request
from datetime import date, datetime
from pathlib import Path

from ..models import Event, Quote, Venue, VenueKind
from ..odds import move_ticks

BASE_URL = "https://www.football-data.co.uk/mmz4281/{season}/{league}.csv"
UK_BOOKMAKERS = {
    "B365": "Bet365", "BW": "Bwin", "BF": "Betfair Sportsbook", "WH": "William Hill",
    "BFD": "Betfred", "BV": "BetVictor", "PP": "Paddy Power", "SKB": "Sky Bet",
    "LB": "Ladbrokes", "CL": "Coral",
}
LEAGUES = {"E0": "Premier League", "E1": "Championship", "E2": "League One",
           "SC0": "Scottish Premiership"}
OUTCOMES = ("H", "D", "A")


def download(dest: Path, seasons=("2425", "2526"), leagues=tuple(LEAGUES)) -> list[Path]:
    """Fetch CSVs into dest. Returns the files written."""
    dest.mkdir(parents=True, exist_ok=True)
    out = []
    for season in seasons:
        for league in leagues:
            url = BASE_URL.format(season=season, league=league)
            req = urllib.request.Request(url, headers={"User-Agent": "paperbet/0.1"})
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = resp.read()
            path = dest / f"{league}_{season}.csv"
            path.write_bytes(data)
            out.append(path)
    return out


def _f(row: dict, key: str) -> float | None:
    try:
        v = float(row.get(key) or "")
    except ValueError:
        return None
    return v if v > 1.0 else None


def _parse_date(s: str) -> date:
    for fmt in ("%d/%m/%Y", "%d/%m/%y"):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    raise ValueError(f"bad date {s!r}")


def rows_to_events(rows, league: str, closing: bool, exchange_commission: float,
                   lay_ticks: int, max_exchange_gap: float):
    """Yield (match_date, Event) for usable rows."""
    c = "C" if closing else ""
    for i, row in enumerate(rows):
        if not row.get("Date") or row.get("FTR") not in OUTCOMES:
            continue
        avg = [_f(row, f"Avg{c}{o}") for o in OUTCOMES]
        bfe = [_f(row, f"BFE{c}{o}") for o in OUTCOMES]
        if None in avg or None in bfe:
            continue
        inv = [1 / a for a in avg]
        total = sum(inv)
        probs = [x / total for x in inv]                # no-margin consensus
        if any(abs(b * p - 1) > max_exchange_gap for b, p in zip(bfe, probs)):
            continue                                     # exchange price looks stale
        quotes = []
        for k, o in enumerate(OUTCOMES):
            q = {"Betfair": Quote(back=bfe[k], back_size=float("inf"),
                                  lay=move_ticks(bfe[k], lay_ticks), lay_size=float("inf"))}
            for code, name in UK_BOOKMAKERS.items():
                price = _f(row, f"{code}{c}{o}")
                if price:
                    q[name] = Quote(back=price, back_size=float("inf"))
            quotes.append(q)
        yield _parse_date(row["Date"]), Event(
            event_id=f"{league}-{row['Date']}-{row.get('HomeTeam')}-{row.get('AwayTeam')}",
            day=0, name=f"{row.get('HomeTeam')} v {row.get('AwayTeam')} ({LEAGUES.get(league, league)})",
            selections=["Home", "Draw", "Away"], true_probs=probs, quotes=quotes,
            actual_winner=OUTCOMES.index(row["FTR"]))


class HistoricalFeed:
    """Replays real matches day by day. Day 0 is the first match date."""

    def __init__(self, files: list[Path], closing: bool = False,
                 exchange_commission: float = 0.05, lay_ticks: int = 1,
                 max_exchange_gap: float = 0.05, bookie_max_stake: float = 200.0):
        self.venues = {"Betfair": Venue("Betfair", VenueKind.EXCHANGE, exchange_commission)}
        for name in UK_BOOKMAKERS.values():
            self.venues[name] = Venue(name, VenueKind.BOOKMAKER, 0.0)
        self.bookie_max_stake = {n: bookie_max_stake for n in UK_BOOKMAKERS.values()}
        dated: list[tuple[date, Event]] = []
        for path in files:
            league = Path(path).stem.split("_")[0]
            text = Path(path).read_text(encoding="latin-1")
            rows = csv.DictReader(io.StringIO(text))
            dated.extend(rows_to_events(rows, league, closing, exchange_commission,
                                        lay_ticks, max_exchange_gap))
        if not dated:
            raise ValueError("no usable matches with Betfair Exchange prices")
        self.start = min(d for d, _ in dated)
        self.end = max(d for d, _ in dated)
        self.num_days = (self.end - self.start).days + 1
        self._by_day: dict[int, list[Event]] = {}
        for d, ev in dated:
            idx = (d - self.start).days
            ev.day = idx
            self._by_day.setdefault(idx, []).append(ev)
        self.num_matches = len(dated)

    def events_for_day(self, day: int) -> list[Event]:
        # Fresh copies so repeated runs don't share settlement state.
        out = []
        for ev in self._by_day.get(day, []):
            out.append(Event(ev.event_id, ev.day, ev.name, list(ev.selections),
                             list(ev.true_probs), ev.quotes, None, ev.actual_winner))
        return out


if __name__ == "__main__":
    import argparse

    p = argparse.ArgumentParser(description="Download football-data.co.uk odds files")
    p.add_argument("--dest", type=Path, default=Path("data"))
    p.add_argument("--seasons", default="2425,2526,2627", help="e.g. 2425 for 2024/25")
    p.add_argument("--leagues", default=",".join(LEAGUES))
    a = p.parse_args()
    files = download(a.dest, tuple(a.seasons.split(",")), tuple(a.leagues.split(",")))
    print("\n".join(str(f) for f in files))
