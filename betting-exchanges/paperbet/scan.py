"""Scan live prices once and log every arb found. Paper only: nothing is bet.

    ODDS_API_KEY=... python3 -m paperbet.scan --sports soccer_epl --log results/live_arbs.csv

Each run costs one Odds API credit per sport. Run it a few times a day (cron
or by hand) and the log builds up a record of how often real arbs appear.
"""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

from .feeds.oddsapi import DEFAULT_SPORTS, OddsApiError, OddsApiFeed, now_utc
from .models import Event, Venue
from .odds import hedge

FIELDS = ["scanned_at", "kind", "event", "selection", "back_venue", "back_odds",
          "lay_venue", "lay_odds", "lay_size", "margin_pct", "profit_on_10"]


def find_arbs(events: list[Event], venues: dict[str, Venue], min_margin: float) -> list[dict]:
    out = []
    for ev in events:
        for sel, q in enumerate(ev.quotes):
            for lay_name, lq in q.items():
                lv = venues[lay_name]
                if not lv.is_exchange or lq.lay is None:
                    continue
                for back_name, bq in q.items():
                    if back_name == lay_name:
                        continue
                    bv = venues[back_name]
                    h = hedge(10.0, bq.back, lq.lay, lv.commission, bv.commission)
                    m = h.locked_profit / 10.0
                    if m >= min_margin:
                        out.append({
                            "kind": "cross_exchange" if bv.is_exchange else "bookie_vs_exchange",
                            "event": ev.name, "selection": ev.selections[sel],
                            "back_venue": back_name, "back_odds": bq.back,
                            "lay_venue": lay_name, "lay_odds": lq.lay,
                            "lay_size": "" if lq.lay_size == float("inf") else lq.lay_size,
                            "margin_pct": round(m * 100, 2),
                            "profit_on_10": round(h.locked_profit, 2),
                        })
    out.sort(key=lambda r: r["margin_pct"], reverse=True)
    return out


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(description="Log live arbs (paper only)")
    p.add_argument("--sports", default=",".join(DEFAULT_SPORTS))
    p.add_argument("--min-margin", type=float, default=0.0,
                   help="as a fraction, e.g. 0.005 for 0.5%%")
    p.add_argument("--log", type=Path, default=Path("results/live_arbs_log.csv"))
    a = p.parse_args(argv)

    feed = OddsApiFeed([s.strip() for s in a.sports.split(",") if s.strip()])
    try:
        events = feed.snapshot()
    except OddsApiError as e:
        raise SystemExit(f"Could not read prices: {e}")
    arbs = find_arbs(events, feed.venues, a.min_margin)
    stamp = now_utc()
    a.log.parent.mkdir(parents=True, exist_ok=True)
    new = not a.log.exists()
    with open(a.log, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new:
            w.writeheader()
        for r in arbs:
            w.writerow({"scanned_at": stamp, **r})
    exch = sorted(n for n, v in feed.venues.items() if v.is_exchange)
    print(f"{stamp}: {len(events)} events, {len(feed.venues)} venues "
          f"(exchanges: {', '.join(exch) or 'none'}), {len(arbs)} arbs "
          f">= {a.min_margin:.1%}. Credits left: {feed.credits_remaining}")
    for r in arbs[:10]:
        print(f"  {r['margin_pct']:>5.2f}%  {r['selection']} | back {r['back_venue']} "
              f"{r['back_odds']} / lay {r['lay_venue']} {r['lay_odds']} | {r['event']}")


if __name__ == "__main__":
    main()
