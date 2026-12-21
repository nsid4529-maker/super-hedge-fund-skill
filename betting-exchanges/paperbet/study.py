"""Quant study on real football odds (football-data.co.uk). Paper only.

Answers four questions with the maths in quant.py:
1. Which way of removing the bookmaker margin gives the most accurate
   probabilities? (log loss and Brier score on real results)
2. Is there a favourite-longshot bias, and can backing at Betfair exploit it?
3. Does value betting work: backing at the best UK bookmaker (or Betfair)
   when the price beats Pinnacle's margin-free opening probability? Judged by
   profit, t-stat, probabilistic and deflated Sharpe, and closing line value
   against Pinnacle's margin-free closing probability.
4. How should a £100 bankroll stake those bets: flat, or a fraction of Kelly?

Decisions use opening prices only (the Tuesday/Friday snapshot); closing
prices are used only to grade the bets afterwards, so nothing looks ahead.

    python3 -m paperbet.feeds.footballdata --dest data --seasons 2223,2324,2425,2526 \
        --leagues E0,E1,E2,E3,SC0,SP1,D1,I1,F1
    python3 -m paperbet.study data/*.csv --out results/study
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import math
from datetime import datetime
from pathlib import Path
from statistics import fmean

from . import quant as q
from .feeds.footballdata import UK_BOOKMAKERS, _f, _parse_date

OUTCOMES = ("H", "D", "A")
METHODS = ("multiplicative", "power", "shin")
THRESHOLDS = (0.0, 0.02, 0.04, 0.06, 0.08)   # minimum expected value per £1
COMMISSION = 0.05


def load(files) -> list[dict]:
    rows = []
    for path in files:
        text = Path(path).read_text(encoding="latin-1")
        for r in csv.DictReader(io.StringIO(text)):
            if r.get("FTR") in OUTCOMES and r.get("Date"):
                r["_date"] = _parse_date(r["Date"])
                r["_div"] = Path(path).stem.split("_")[0]
                rows.append(r)
    rows.sort(key=lambda r: (r["_date"], r.get("Time", "")))
    return rows


def prices(r: dict, prefix: str) -> list[float] | None:
    p = [_f(r, f"{prefix}{o}") for o in OUTCOMES]
    return None if None in p else p


def calibration(rows) -> dict:
    """Log loss and Brier score of each margin-removal method, on the closing
    market average and on Pinnacle's close. Lower is better."""
    out = {}
    for source in ("AvgC", "PSC"):
        scores = {m: [0.0, 0.0] for m in METHODS}
        n = 0
        for r in rows:
            odds = prices(r, source)
            if odds is None:
                continue
            k = OUTCOMES.index(r["FTR"])
            n += 1
            for m in METHODS:
                p = q.fair_probs(odds, m)
                scores[m][0] -= math.log(max(p[k], 1e-12))
                scores[m][1] += sum((p[i] - (i == k)) ** 2 for i in range(3))
        out[source] = {"matches": n, **{m: {"log_loss": s[0] / n, "brier": s[1] / n}
                                        for m, s in scores.items()}}
        out[source]["avg_overround"] = fmean(q.overround(prices(r, source)) for r in rows
                                             if prices(r, source))
    return out


def longshot_bias(rows) -> list[dict]:
    """Group selections by closing market-average fair probability and compare
    with how often they won; also the return from backing each at the Betfair
    Exchange closing price after 5% commission."""
    edges = [0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 1.01]
    buckets = [{"lo": lo, "hi": hi, "p": [], "won": [], "bf": []} for lo, hi in zip(edges, edges[1:])]
    for r in rows:
        odds = prices(r, "AvgC")
        if odds is None:
            continue
        bfe = prices(r, "BFEC")
        for i, p in enumerate(q.fair_probs(odds, "multiplicative")):
            b = next(b for b in buckets if b["lo"] <= p < b["hi"])
            won = r["FTR"] == OUTCOMES[i]
            b["p"].append(p)
            b["won"].append(won)
            if bfe:
                b["bf"].append((bfe[i] - 1) * (1 - COMMISSION) if won else -1.0)
    out = []
    for b in buckets:
        n = len(b["p"])
        if not n:
            continue
        freq = fmean(b["won"])
        se = math.sqrt(freq * (1 - freq) / n) if 0 < freq < 1 else 0
        row = {"fair_prob_range": f"{b['lo']:.0%}-{min(b['hi'], 1):.0%}", "selections": n,
               "implied": fmean(b["p"]), "won": freq,
               "t_won_vs_implied": (freq - fmean(b["p"])) / se if se else None}
        if len(b["bf"]) > 30:
            row.update(betfair_bets=len(b["bf"]), betfair_return=fmean(b["bf"]),
                       betfair_t=q.t_stat(b["bf"]))
        out.append(row)
    return out


def value_bets(rows, venue: str, threshold: float) -> list[dict]:
    """Bets the rule would have placed. venue 'bookmaker' = best UK bookmaker
    opening price; 'betfair' = Betfair Exchange opening back price."""
    bets = []
    for r in rows:
        pin_open, pin_close = prices(r, "PS"), prices(r, "PSC")
        if pin_open is None or pin_close is None:
            continue
        fair = q.fair_probs(pin_open, "shin")
        close = q.fair_probs(pin_close, "shin")
        best = None
        for i, o in enumerate(OUTCOMES):
            if venue == "betfair":
                odds, c, who = _f(r, f"BFE{o}"), COMMISSION, "Betfair"
            else:
                quotes = [(_f(r, f"{code}{o}"), name) for code, name in UK_BOOKMAKERS.items()]
                quotes = [x for x in quotes if x[0]]
                if not quotes:
                    continue
                (odds, who), c = max(quotes), 0.0
            if not odds:
                continue
            ev = q.back_ev(fair[i], odds, c)
            if ev > threshold and (best is None or ev > best["ev"]):
                won = r["FTR"] == o
                best = {"date": r["_date"].isoformat(), "div": r["_div"],
                        "match": f"{r['HomeTeam']} v {r['AwayTeam']}", "pick": o, "venue": who,
                        "odds": odds, "p": fair[i], "ev": ev,
                        # CLV: expected return per £1 if Pinnacle's close is the truth.
                        "clv": q.back_ev(close[i], odds, c),
                        "pnl": (odds - 1) * (1 - c) if won else -1.0, "commission": c}
        if best:
            bets.append(best)
    return bets


def grade(bets, trials: int) -> dict:
    if len(bets) < 30:
        return {"bets": len(bets)}
    pnl = [b["pnl"] for b in bets]
    clv = [b["clv"] for b in bets]
    roi, sd = fmean(pnl), math.sqrt(fmean([(x - fmean(pnl)) ** 2 for x in pnl]))
    return {"bets": len(bets), "avg_odds": fmean(b["odds"] for b in bets),
            "expected_ev": fmean(b["ev"] for b in bets), "roi": roi, "t": q.t_stat(pnl),
            "psr": q.psr(pnl), "dsr": q.dsr(pnl, trials),
            "clv": fmean(clv), "clv_t": q.t_stat(clv),
            "share_beating_close": sum(c > 0 for c in clv) / len(clv),
            "bets_needed_at_this_roi": q.bets_needed(roi, sd) if roi > 0 else None,
            # CLV varies far less from bet to bet than profit does, so it proves an edge sooner.
            "bets_needed_at_this_clv": (q.bets_needed(fmean(clv), math.sqrt(fmean([(x - fmean(clv)) ** 2 for x in clv])))
                                        if fmean(clv) > 0 else None)}


def staking(bets, bankroll=100.0, min_stake=1.0, cap=0.05) -> dict:
    """Replay the bets in date order with different staking plans."""
    plans = {"flat £2": None, "quarter Kelly": 0.25, "half Kelly": 0.5, "full Kelly": 1.0}
    out = {}
    for name, frac in plans.items():
        x, curve = bankroll, [bankroll]
        for b in bets:
            if frac is None:
                stake = 2.0
            else:
                stake = min(x * frac * q.kelly(b["p"], b["odds"], b["commission"]), x * cap)
                if stake < min_stake:
                    continue
            if stake > x:
                break
            x += stake * b["pnl"]
            curve.append(x)
        dd, longest = q.drawdown(curve)
        out[name] = {"final": x, "bets_placed": len(curve) - 1, "max_drawdown": dd,
                     "longest_bets_under_water": longest}
    return out


def run(files, out_dir: Path | None) -> dict:
    rows = load(files)
    res = {"matches": len(rows), "from": rows[0]["_date"].isoformat(),
           "to": rows[-1]["_date"].isoformat(),
           "calibration": calibration(rows), "longshot_bias": longshot_bias(rows)}
    trials = 2 * len(THRESHOLDS)
    res["value_betting"] = {"trials": trials, "chance_of_a_false_winner": q.prob_false_win(trials),
                            "rules": []}
    kept = {}
    for venue in ("bookmaker", "betfair"):
        for th in THRESHOLDS:
            bets = value_bets(rows, venue, th)
            kept[(venue, th)] = bets
            res["value_betting"]["rules"].append({"venue": venue, "min_ev": th, **grade(bets, trials)})
    # Stake the bookmaker rule at 4%+ (a middle threshold, chosen before seeing results).
    res["staking_bookmaker_4pct"] = staking(kept[("bookmaker", 0.04)])
    if out_dir:
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "summary.json").write_text(json.dumps(res, indent=2, default=str))
        (out_dir / "report.md").write_text(render(res))
        with open(out_dir / "value_bets_bookmaker_4pct.csv", "w", newline="") as f:
            bets = kept[("bookmaker", 0.04)]
            if bets:
                w = csv.DictWriter(f, fieldnames=list(bets[0]))
                w.writeheader()
                w.writerows(bets)
    return res


def _p(x, d=1):
    return "n/a" if x is None else f"{x * 100:.{d}f}%"


def render(r: dict) -> str:
    L = ["# Quant study on real football odds", "",
         f"{r['matches']:,} matches, {r['from']} to {r['to']}, football-data.co.uk. Paper only.", "",
         "## 1. Removing the margin: which method is most accurate?", "",
         "| Prices | Matches | Avg margin | Method | Log loss | Brier |", "|---|---|---|---|---|---|"]
    for src, v in r["calibration"].items():
        for m in METHODS:
            L.append(f"| {'market average, closing' if src == 'AvgC' else 'Pinnacle, closing'} | "
                     f"{v['matches']:,} | {_p(v['avg_overround'])} | {m} | {v[m]['log_loss']:.5f} | "
                     f"{v[m]['brier']:.5f} |")
    L += ["", "## 2. Favourite-longshot bias (closing market average)", "",
          "| Fair probability | Selections | Implied | Won | t | Back at Betfair close: return per £1 | t |",
          "|---|---|---|---|---|---|---|"]
    for b in r["longshot_bias"]:
        L.append(f"| {b['fair_prob_range']} | {b['selections']:,} | {_p(b['implied'])} | {_p(b['won'])} | "
                 f"{'n/a' if b['t_won_vs_implied'] is None else f'{b['t_won_vs_implied']:.2f}'} | "
                 f"{_p(b.get('betfair_return'))} | {'n/a' if b.get('betfair_t') is None else f'{b['betfair_t']:.2f}'} |")
    v = r["value_betting"]
    L += ["", "## 3. Value betting against Pinnacle's margin-free opening price", "",
          f"{v['trials']} rules were tried (2 venues x 5 thresholds), so the chance that at least one "
          f"looks significant by luck is {_p(v['chance_of_a_false_winner'], 0)}. Grade with the deflated "
          "Sharpe, and with closing line value (CLV) against Pinnacle's margin-free close.", "",
          "| Venue | Min EV | Bets | Avg odds | Expected EV | Profit per £1 | t | Prob. edge > 0 | Deflated | CLV | CLV t | Bets needed (profit / CLV) |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for x in v["rules"]:
        if "roi" not in x:
            L.append(f"| {x['venue']} | {_p(x['min_ev'], 0)} | {x['bets']} | | | | | | | | | |")
            continue
        L.append(f"| {x['venue']} | {_p(x['min_ev'], 0)} | {x['bets']:,} | {x['avg_odds']:.2f} | {_p(x['expected_ev'])} | "
                 f"{_p(x['roi'])} | {x['t']:.2f} | {_p(x['psr'], 0)} | {_p(x['dsr'], 0)} | {_p(x['clv'])} | "
                 f"{x['clv_t']:.1f} | {x['bets_needed_at_this_roi'] or 'n/a'} / {x['bets_needed_at_this_clv'] or 'n/a'} |")
    L += ["", "## 4. Staking £100 on the bookmaker rule at 4%+ (bets in date order)", "",
          "| Plan | Final | Bets placed | Max drawdown | Longest run under water (bets) |", "|---|---|---|---|---|"]
    for name, s in r["staking_bookmaker_4pct"].items():
        L.append(f"| {name} | £{s['final']:,.2f} | {s['bets_placed']:,} | {_p(s['max_drawdown'])} | {s['longest_bets_under_water']} |")
    L += ["", "Caveats: UK bookmakers restrict accounts that win this way, usually within weeks, so "
          "the bookmaker rows overstate what anyone could stake. Kelly staking here replays bets one "
          "at a time although many run on the same day. Betfair opening prices are the back price "
          "only, with no liquidity shown."]
    return "\n".join(L) + "\n"


def main(argv=None) -> None:
    p = argparse.ArgumentParser(description="Quant study on football-data.co.uk odds")
    p.add_argument("files", nargs="+", type=Path)
    p.add_argument("--out", type=Path)
    a = p.parse_args(argv)
    print(render(run(a.files, a.out)))


if __name__ == "__main__":
    main()
