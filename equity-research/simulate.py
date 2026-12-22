"""Monte Carlo of a year in the Share Fund and in a basket of small companies, from £100.

  python3 simulate.py --cache DIR [--runs 20000]

Each simulated year strings together random 21-day blocks of real days from the last ten years. Every share uses the
same days, so shares still fall together as they really did. Only the size and shape of the moves come from history:
each share's own past average return is removed, because these companies were chosen knowing how they had done.
What replaces it is the assumption being tested:

  no skill      cash + beta x the extra return of world shares
  our values    the probability-weighted 12-month value in portfolio.csv (1/4 low, 1/2 base, 1/4 high)
  halfway       the average of the two

Needs numpy, and DIR/<ticker>.json from Yahoo's chart API (range=10y, interval=1d, events=div).
"""
from __future__ import annotations

import argparse
import csv
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

import ledger as L

HERE = Path(__file__).parent
DAYS, BLOCK = 252, 21
CASH = 0.04
EXTRA = 0.04        # assumed return of world shares above cash, a year
SMALL_COST = 0.0085 # small companies, round trip: 0.3% currency + an assumed 0.55% spread
SMALL = ("PVH NWPX KTB EVC BLBD OII GRC TPC ENS LPG ARDT PSIX WWW MWA TILE MCRI SFM ADEA EPAC DORM CENX APOG ZD SHOO "
         "INVX GOLF NVST INVA LCII HAYW FND").split()


def load(cache: Path, ticker: str) -> tuple[dict, dict, float]:
    """Total-return price and plain price by date, and the last 12 months' dividends."""
    r = json.loads((cache / f"{ticker}.json").read_text())["chart"]["result"][0]
    off = r["meta"].get("gmtoffset", 0)
    day = [datetime.fromtimestamp(t + off, timezone.utc).date() for t in r["timestamp"]]
    q = r["indicators"]
    adj = {d: p for d, p in zip(day, q["adjclose"][0]["adjclose"]) if p}
    close = {d: p for d, p in zip(day, q["quote"][0]["close"]) if p}
    paid = r.get("events", {}).get("dividends", {}).values()
    return adj, close, sum(v["amount"] for v in paid if v["date"] > r["timestamp"][-1] - 365 * 86400)


def history(cache: Path, tickers: list[str], rng) -> tuple[np.ndarray, dict]:
    """Daily returns with each average removed, one column per ticker plus the pound's. Days before a share was listed
    are filled with its beta to small US companies plus random draws of its own leftover moves."""
    data = {t: load(cache, t) for t in {*tickers, L.WORLD, "IWM"}}
    fx = L.Series(load(cache, L.FX)[1])
    days = sorted(data[L.WORLD][0])[:-1]
    days = [d for d in days if d >= fx._days[0]]
    proxy = np.array([data["IWM"][0].get(d, np.nan) for d in days])
    m = proxy[1:] / proxy[:-1] - 1
    cols = []
    for t in tickers:
        p = np.array([data[t][0].get(d, np.nan) for d in days])
        r = p[1:] / p[:-1] - 1
        ok = ~np.isnan(r)
        if not ok.all():
            beta = np.cov(r[ok], m[ok])[0, 1] / m[ok].var(ddof=1)
            left = r[ok] - r[ok].mean() - beta * (m[ok] - m[ok].mean())
            r[~ok] = beta * m[~ok] + rng.choice(left, (~ok).sum())
        cols.append(r)
    rate = np.array([fx.on(d) for d in days])
    cols.append(rate[:-1] / rate[1:] - 1)       # a dollar's daily change in pounds
    r = np.array(cols).T
    return r - r.mean(axis=0), {t: (list(data[t][1].values())[-1], data[t][2]) for t in tickers}


def paths(r: np.ndarray, target: np.ndarray, runs: int, rng) -> np.ndarray:
    """Growth of 1 in each column, runs x days x columns, with `target` as the average yearly return."""
    starts = rng.integers(0, len(r), (runs, DAYS // BLOCK))
    idx = (starts[:, :, None] + np.arange(BLOCK)).reshape(runs, DAYS) % len(r)     # wraps, so every day is equally likely
    daily = (1 + target) ** (1 / DAYS) - 1
    return np.cumprod(1 + r[idx] + daily, axis=1)


def fund_value(g: np.ndarray, w: np.ndarray, currency: np.ndarray) -> np.ndarray:
    """£100 fund on every day, buy and hold, after the ledger's costs. w is in pounds; shorts are negative."""
    long, short = w > 0, w < 0
    t = np.arange(1, DAYS + 1) / DAYS
    value = 100 + ((g[:, :, long] * currency[:, :, None] - 1) * w[long]).sum(2)
    value -= w[long].sum() * L.LONG_TRADE_COST * 2
    if short.any():
        gain = (g[:, :, short] - 1) * w[short]
        size = -w[short].sum()
        value += gain.sum(2) - np.abs(gain).sum(2) * L.SHORT_FX_ON_PNL - size * L.SHORT_TRADE_COST * 2
        value -= size * L.SHORT_FINANCING * t
    return value


def summary(name: str, v: np.ndarray, world: np.ndarray) -> str:
    end, peak = v[:, -1], np.maximum.accumulate(np.maximum(v, 100), axis=1)
    fall = (v / peak - 1).min(1)
    p = np.percentile(end, [5, 50, 95])
    return (f"{name:28} avg £{end.mean():6.2f}  median £{p[1]:6.2f}  90% £{p[0]:.0f} to £{p[2]:.0f}  lose money {np.mean(end < 100):4.0%}  "
            f"below cash {np.mean(end < 100 * (1 + CASH)):4.0%}  below world {np.mean(end < world[:, -1]):4.0%}  "
            f"lose 30%+ {np.mean(end <= 70):5.1%}  30% fall on the way {np.mean(fall <= -0.3):5.1%}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", type=Path, required=True)
    ap.add_argument("--runs", type=int, default=20000)
    ap.add_argument("--seed", type=int, default=1)
    a = ap.parse_args()
    rng = np.random.default_rng(a.seed)
    with (HERE / "portfolio.csv").open() as f:
        picks = [p for p in csv.DictReader(f) if not p["exit_decided"]]
    names = [p["ticker"] for p in picks]
    every = names + SMALL + [L.WORLD]
    r, last = history(a.cache, every, rng)
    world = r[:, -2]
    beta = np.array([np.cov(r[:, i], world)[0, 1] / world.var(ddof=1) for i in range(len(every))])
    market = CASH + beta * EXTRA
    ours = market.copy()
    for i, p in enumerate(picks):
        if p["base"]:
            price, dividend = last[p["ticker"]]
            ours[i] = ((float(p["low"]) + 2 * float(p["base"]) + float(p["high"])) / 4 + dividend) / price - 1
    w = np.array([float(p["weight_pct"]) * (1 if p["side"] == "long" else -1) for p in picks])
    held = np.array([last[t][1] / last[t][0] for t in every]) * L.DIVIDEND_TAX    # tax on dividends received
    owned = np.array([i >= len(w) or w[i] > 0 for i in range(len(every))])
    cut = held * owned

    chunk, out = 1000, {}
    # Moves that partly reverse within a block, and shares tending to rise with the pound, shift the average year away
    # from the one assumed. Measure that shift with no assumed return, in pounds for shares owned, and take it out.
    rng = np.random.default_rng(a.seed + 1)
    ends = np.zeros(len(every))
    for _ in range(a.runs // chunk):
        g = paths(r, np.zeros(r.shape[1]), chunk, rng)[:, -1]
        ends += (g[:, :-1] * np.where(owned, g[:, -1:], 1)).sum(0)
    shift = ends / (a.runs // chunk * chunk)
    small = slice(len(names), len(names) + len(SMALL))
    small_w = np.full(len(SMALL), 100 / len(SMALL))
    for label, target in (("no skill", market), ("halfway", (market + ours) / 2), ("our values", ours)):
        rng = np.random.default_rng(a.seed + 1)     # the same random years for every assumption
        for _ in range(a.runs // chunk):
            g = paths(r, np.append((1 + target - cut) / shift - 1, 0.0), chunk, rng)
            dollar = g[:, :, -1]
            out.setdefault(f"fund, {label}", []).append(fund_value(g[:, :, :len(w)], w, dollar))
            if label == "no skill":
                tracker = 100 * g[:, :, -2] * dollar
                out.setdefault("world tracker", []).append(tracker)
                basket = 100 * (g[:, :, small] * dollar[:, :, None] * small_w / 100).sum(2) - 100 * SMALL_COST
                out.setdefault("31 small companies", []).append(basket)
                j = every.index("MCRI")
                out.setdefault("one small company (Monarch)", []).append(100 * g[:, :, j] * dollar - 100 * SMALL_COST)
    out = {k: np.concatenate(v) for k, v in out.items()}
    print(f"{a.runs} years, {len(r)} real days, seed {a.seed}. Betas: fund {beta[:len(w)] @ w / 100:.2f}, small companies {beta[small].mean():.2f}")
    for k, v in out.items():
        print(summary(k, v, out["world tracker"]))


if __name__ == "__main__":
    main()
