"""Pre-registered betting edge tests on football-data.co.uk odds. Paper only.

The 14 rules and the pass mark were written down before any result was run
(see the edge-search PREREGISTRATION.md in the project files). A rule passes
only if it makes money in BOTH the earlier and the held-out seasons, its
held-out t-stat is above 2, and its deflated Sharpe over all 20 trials in the
search (6 equity, 14 betting) is above 90%.

One forced change: Betfair Exchange columns only exist from 2024/25, so rules
priced at Betfair use 2024/25 as the earlier period and 2025/26-2026/27 as
held out. Rules priced at bookmakers and Pinnacle use 2022/23-2024/25 and
2025/26 (Pinnacle columns stop after 2025/26).

    python3 -m paperbet.edges data/*.csv --out results/edges
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from statistics import fmean

from . import quant as q
from .feeds.footballdata import UK_BOOKMAKERS, _f
from .odds import move_ticks
from .study import OUTCOMES, load, prices

TRIALS = 20
LOWER = {"E1", "E2", "E3"}
TOP = {"E0", "SP1", "D1", "I1", "F1", "SC0"}


def season(r) -> str:
    d = r["_date"]
    y = d.year if d.month >= 7 else d.year - 1
    return f"{y % 100:02d}{(y + 1) % 100:02d}"


def back(odds, won, c):
    return (odds - 1) * (1 - c) if won else -1.0


def lay(odds, won, c):
    """Per £1 of lay stake: lose odds-1 if the selection wins, else win 1-c."""
    return -(odds - 1) if won else 1 - c


def b1_favourites(r):
    o = prices(r, "BFEC")
    if not o:
        return []
    p = q.fair_probs(o, "multiplicative")
    return [back(o[i], r["FTR"] == OUTCOMES[i], 0.02) for i in range(3) if p[i] >= 0.70]


def b2_lay_longshots(r):
    o = prices(r, "BFEC")
    if not o:
        return []
    p = q.fair_probs(o, "multiplicative")
    return [lay(move_ticks(o[i], 1), r["FTR"] == OUTCOMES[i], 0.02) for i in range(3) if p[i] < 0.10]


def b3_kaunitz(r):
    avg = prices(r, "Avg")
    if not avg:
        return []
    out = []
    for i, o in enumerate(OUTCOMES):
        best = max([x for x in (_f(r, f"{c}{o}") for c in UK_BOOKMAKERS) if x] or [0])
        pc = 1 / avg[i] - 0.05
        if best and pc > 0 and best > 1 / pc:
            out.append(back(best, r["FTR"] == o, 0.0))
    return out


def goals(r):
    try:
        return int(r["FTHG"]) + int(r["FTAG"])
    except (KeyError, ValueError):
        return None


def b4_overunder(r):
    pin = [_f(r, "P>2.5"), _f(r, "P<2.5")]
    b365 = [_f(r, "B365>2.5"), _f(r, "B365<2.5")]
    g = goals(r)
    if None in pin or None in b365 or g is None:
        return []
    fair = q.fair_probs(pin, "shin")
    won = [g > 2.5, g < 2.5]
    return [back(b365[i], won[i], 0.0) for i in range(2) if q.back_ev(fair[i], b365[i]) > 0.02]


def side(k, leagues=None):
    def rule(r):
        o = prices(r, "BFEC")
        if not o or (leagues and r["_div"] not in leagues):
            return []
        return [back(o[k], r["FTR"] == OUTCOMES[k], 0.02)]
    return rule


def b14_two_up(r):
    """Back the favourite at Bet365 with an equal lay at Betfair (+1 tick, 5%).
    Paid as a winner if 2 goals ahead at half time (lower bound of the offer)."""
    if r["_div"] != "E0":
        return []
    b, x = prices(r, "B365C"), prices(r, "BFEC")   # both closing, so the hedge is simultaneous
    try:
        hh, ha = int(r["HTHG"]), int(r["HTAG"])
    except (KeyError, ValueError):
        return []
    if not b or not x:
        return []
    k = 0 if b[0] <= b[2] else 2
    lo = move_ticks(x[k], 1)
    ls = b[k] / (lo - 0.05)                  # equal-profit lay stake per £1 back
    won = r["FTR"] == OUTCOMES[k]
    lead = (hh - ha) if k == 0 else (ha - hh)
    paid = won or lead >= 2
    pnl = (b[k] - 1 if paid else -1.0) + (-ls * (lo - 1) if won else ls * 0.95)
    return [pnl]


RULES = {
    "B1 back 70%+ favourites at Betfair close (2%)": ("betfair", b1_favourites),
    "B2 lay sub-10% longshots at Betfair close +1 tick (2%)": ("betfair", b2_lay_longshots),
    "B3 Kaunitz consensus rule, best UK bookmaker": ("bookmaker", b3_kaunitz),
    "B4 over/under 2.5 at Bet365 vs Pinnacle, EV > 2%": ("bookmaker", b4_overunder),
    "B5 back every home team at Betfair close (2%)": ("betfair", side(0)),
    "B6 back every away team": ("betfair", side(2)),
    "B7 back every draw": ("betfair", side(1)),
    "B8 home, English Championship to League Two": ("betfair", side(0, LOWER)),
    "B9 away, English Championship to League Two": ("betfair", side(2, LOWER)),
    "B10 draw, English Championship to League Two": ("betfair", side(1, LOWER)),
    "B11 home, top leagues": ("betfair", side(0, TOP)),
    "B12 away, top leagues": ("betfair", side(2, TOP)),
    "B13 draw, top leagues": ("betfair", side(1, TOP)),
    "B14 Bet365 2 Up on the favourite, half-time lower bound": ("betfair", b14_two_up),
}
PERIODS = {"bookmaker": ({"2223", "2324", "2425"}, {"2526"}),
           "betfair": ({"2425"}, {"2526", "2627"})}


def grade(xs):
    if len(xs) < 30:
        return {"bets": len(xs)}
    return {"bets": len(xs), "return_per_1": fmean(xs), "t": q.t_stat(xs)}


def run(files, out: Path | None) -> dict:
    rows = load(files)
    res = {}
    for name, (kind, rule) in RULES.items():
        early, late = PERIODS[kind]
        a, b = [], []
        for r in rows:
            s = season(r)
            if s in early:
                a += rule(r)
            elif s in late:
                b += rule(r)
        verdict = {"earlier": grade(a), "held_out": grade(b)}
        both = a + b
        if len(both) > 30:
            verdict["deflated_sharpe"] = q.dsr(both, TRIALS)
        ok = (verdict["earlier"].get("return_per_1", -1) > 0 and verdict["held_out"].get("return_per_1", -1) > 0
              and verdict["held_out"].get("t", 0) > 2 and verdict.get("deflated_sharpe", 0) > 0.9)
        verdict["passes"] = ok
        res[name] = verdict
    if out:
        out.mkdir(parents=True, exist_ok=True)
        (out / "summary.json").write_text(json.dumps(res, indent=2))
        (out / "report.md").write_text(render(res))
    return res


def render(res) -> str:
    L = ["# Pre-registered betting edge tests", "",
         "Flat £1 per bet. Passes only if profitable in both periods, held-out t > 2 and deflated Sharpe > 90% over 20 trials.", "",
         "| Rule | Earlier: bets | return per £1 | t | Held out: bets | return per £1 | t | Deflated | Passes |",
         "|---|---|---|---|---|---|---|---|---|"]
    for k, v in res.items():
        e, h = v["earlier"], v["held_out"]
        f = lambda g, key, fmt: (fmt.format(g[key]) if key in g else "")
        L.append(f"| {k} | {e['bets']} | {f(e, 'return_per_1', '{:+.1%}')} | {f(e, 't', '{:.2f}')} | {h['bets']} | "
                 f"{f(h, 'return_per_1', '{:+.1%}')} | {f(h, 't', '{:.2f}')} | "
                 f"{'{:.0%}'.format(v['deflated_sharpe']) if 'deflated_sharpe' in v else ''} | {'yes' if v['passes'] else 'no'} |")
    return "\n".join(L) + "\n"


def main(argv=None):
    p = argparse.ArgumentParser(description="Pre-registered betting edge tests")
    p.add_argument("files", nargs="+", type=Path)
    p.add_argument("--out", type=Path)
    a = p.parse_args(argv)
    print(render(run(a.files, a.out)))


if __name__ == "__main__":
    main()
