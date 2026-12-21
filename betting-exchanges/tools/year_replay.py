"""Replay both paper agents (Smarkets 2%, Betfair 5%) over the last 12 months
of real football-data.co.uk prices and results, from £100 each, and break
down returns by month and bet type. Writes results/year_replay/.

    python3 tools/year_replay.py [--start 2025-12-15] [--weeks 52]

Offers and account restrictions are the agent's assumptions; prices and
results are real. Never touches the live agent_state folders.
"""

from __future__ import annotations

import argparse
import collections
import functools
import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import paperbet.agent as A  # noqa: E402

_cache: dict[str, list[dict]] = {}


def _get(url: str) -> list[dict]:
    if url not in _cache:
        try:
            _cache[url] = A._fetch_csv(url)
        except Exception:
            _cache[url] = []
    return [dict(r) for r in _cache[url]]


def _seasons(start: date, end: date) -> list[str]:
    """Season codes (e.g. 2526) covering start..end; seasons start 1 July."""
    first = start.year if start.month >= 7 else start.year - 1
    last = end.year if end.month >= 7 else end.year - 1
    return [f"{y % 100:02d}{(y + 1) % 100:02d}" for y in range(first, last + 1)]


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--start", default="2025-12-15")
    p.add_argument("--weeks", type=int, default=52)
    a = p.parse_args()
    start = date.fromisoformat(a.start)
    seasons = _seasons(start, date.fromordinal(start.toordinal() + 7 * a.weeks))

    def fetch(url: str) -> list[dict]:  # every season in range, for that league
        div = url.rsplit("/", 1)[1][:-4]
        rows = []
        for s in seasons:
            rows += _get(A.RESULTS_URL.format(season=s, div=div))
        return rows

    out_dir = ROOT / "results" / "year_replay"
    summary = {}
    lines = [f"# Year replay from {start}, {a.weeks} weeks, £100 each", ""]
    for name, prof in A.PROFILES.items():
        orig = A.AgentConfig
        A.AgentConfig = functools.partial(orig, commission=prof["commission"])
        try:
            A.demo(start, a.weeks, out_dir / f"state_{name}", fetch=fetch)
        finally:
            A.AgentConfig = orig
        st = json.loads((out_dir / f"state_{name}" / "state.json").read_text())
        settled = [b for b in st["bets"] if b["status"] == "settled"]
        by_kind = collections.defaultdict(lambda: [0, 0.0])
        by_month = collections.defaultdict(float)
        for b in settled:
            by_kind[b["kind"]][0] += 1
            by_kind[b["kind"]][1] += b["pnl"]
            by_month[b["settled"][:7]] += b["pnl"]
        open_locked = sum(b["expected"] for b in st["bets"] if b["status"] == "open")
        total = sum(b["pnl"] for b in settled)
        summary[name] = {"settled_pnl": round(total, 2), "open_locked": round(open_locked, 2),
                         "by_kind": {k: [n, round(v, 2)] for k, (n, v) in by_kind.items()},
                         "by_month": {k: round(v, 2) for k, v in sorted(by_month.items())},
                         "restricted": sum(x["restricted"] for x in st["accounts"].values()),
                         "signups": sum(x["signup_done"] for x in st["accounts"].values())}
        lines += [f"## {name} ({prof['commission']:.0%})", "",
                  f"Settled P&L £{total:.2f} (+£{open_locked:.2f} locked in open bets); "
                  f"sign-ups {summary[name]['signups']}, restricted {summary[name]['restricted']}", "",
                  "| Bet type | Bets | P&L |", "|---|---|---|"]
        lines += [f"| {k} | {n} | £{v:.2f} |" for k, (n, v) in by_kind.items()]
        lines += ["", "| Month | P&L |", "|---|---|"]
        lines += [f"| {m} | £{v:.2f} |" for m, v in sorted(by_month.items())] + [""]
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=1))
    (out_dir / "report.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
