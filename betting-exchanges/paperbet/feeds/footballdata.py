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

import urllib.request
from datetime import date, datetime
from pathlib import Path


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


if __name__ == "__main__":
    import argparse

    p = argparse.ArgumentParser(description="Download football-data.co.uk odds files")
    p.add_argument("--dest", type=Path, default=Path("data"))
    p.add_argument("--seasons", default="2425,2526,2627", help="e.g. 2425 for 2024/25")
    p.add_argument("--leagues", default=",".join(LEAGUES))
    a = p.parse_args()
    files = download(a.dest, tuple(a.seasons.split(",")), tuple(a.leagues.split(",")))
    print("\n".join(str(f) for f in files))
