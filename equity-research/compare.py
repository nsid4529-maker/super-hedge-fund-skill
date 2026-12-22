"""How often the Share Fund beats the major indexes over a year, split by what world shares did.

  python3 compare.py --cache DIR [--runs 20000]

Uses simulate.py's method and assumptions. Every index is in pounds and is assumed to earn cash plus its beta times the extra
return of world shares, so none is favoured for its past. Versions of the fund compared:

  as held         portfolio.csv with the crash cover
  tracker, no bets against   the same longs, no shorts, and the spare cash in a world tracker, with the cover
  the same, no cover         as above without the cover

DIR also needs QQQ.json and ISF.L.json. Needs numpy.
"""
from __future__ import annotations

import argparse
import csv
from pathlib import Path

import numpy as np

import hedges as H
import ledger as L
import simulate as S

INDEXES = {"S&P 500": "SPY", "Nasdaq 100": "QQQ", "FTSE 100": "ISF.L", "World": L.WORLD}
BANDS = [("fell 10%+", -9, -0.10), ("fell 0-10%", -0.10, 0.0), ("rose 0-10%", 0.0, 0.10), ("rose 10-20%", 0.10, 0.20), ("rose 20%+", 0.20, 9)]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", type=Path, required=True)
    ap.add_argument("--runs", type=int, default=20000)
    a = ap.parse_args()
    rng = np.random.default_rng(1)
    with (S.HERE / "portfolio.csv").open() as f:
        picks = [p for p in csv.DictReader(f) if not p["exit_decided"]]
    names = [p["ticker"] for p in picks]
    every = names + list(INDEXES.values())
    r, last = S.history(a.cache, every, rng)
    r[:, every.index("ISF.L")] += r[:, -1] * -1     # priced in pounds: undo the dollar conversion applied to every column below
    r -= r.mean(axis=0)
    n, world = len(names), r[:, len(every) - 1]
    beta = np.array([np.cov(r[:, i], world)[0, 1] / world.var(ddof=1) for i in range(len(every))])
    market = S.CASH + beta * S.EXTRA
    ours = market.copy()
    for i, p in enumerate(picks):
        price, dividend = last[p["ticker"]]
        ours[i] = ((float(p["low"]) + 2 * float(p["base"]) + float(p["high"])) / 4 + dividend) / price - 1
    w = np.array([float(p["weight_pct"]) * (1 if p["side"] == "long" else -1) for p in picks])
    owned = np.r_[w > 0, np.ones(len(INDEXES), bool)]
    cut = np.array([last[t][1] / last[t][0] for t in every]) * L.DIVIDEND_TAX * owned
    cut[every.index("ISF.L")] = 0
    hedge = {h.kind: h for h in H.read_hedges(S.HERE / "hedges.csv") if not h.exit_decided}
    marks = H.read_marks(S.HERE / "marks.csv")
    p, c = hedge["put"], hedge["cds"]
    terms = (H.latest(marks[p.volatility], p.decided)[1], H.latest(marks[c.underlying], c.decided)[1], p.size_pct, p.strike_pct, c.size_pct)

    def years(target, shift, seed=2):
        rng = np.random.default_rng(seed)
        for _ in range(a.runs // 1000):
            yield S.paths(r, np.append((1 + target - cut) / shift - 1, 0.0), 1000, rng)

    shift = np.mean([(g[:, -1, :-1] * np.where(owned, g[:, -1, -1:], 1)).mean(0) for g in years(cut, np.ones(len(every)))], axis=0)
    long_only = np.where(w > 0, w, 0)
    spare = 100 - long_only.sum()
    for label, target in (("picks no better than average", market), ("halfway", (market + ours) / 2), ("our views right", ours)):
        out: dict[str, list] = {}
        for g in years(target, shift):
            fx = g[:, :, -1]
            put, cds = S.cover(g[:, :, n], fx, *terms)
            held = S.fund_value(g[:, :, :n], w, fx)
            full = S.fund_value(g[:, :, :n], long_only, fx) + spare * (g[:, :, n + 3] * fx - 1) - spare * L.LONG_TRADE_COST * 2
            row = {"as held": held + put + cds, "tracker, no bets against": full + put + cds, "the same, no cover": full}
            row |= {k: 100 * g[:, :, n + i] * fx for i, k in enumerate(INDEXES)}
            for k, v in row.items():
                out.setdefault(k, []).append(np.c_[v[:, -1], (v / np.maximum(np.maximum.accumulate(v, 1), 100) - 1).min(1)])
        out = {k: np.concatenate(v) for k, v in out.items()}
        move = out["World"][:, 0] / 100 - 1
        print(f"\n== {label} ==")
        for k, v in out.items():
            lo, hi = np.percentile(v[:, 0], [5, 95])
            print(f"{k:26} avg £{v[:, 0].mean():.1f}  90% £{lo:.0f} to £{hi:.0f}  worst 1% £{np.percentile(v[:, 0], 1):.0f}  30% fall on the way {np.mean(v[:, 1] <= -0.3):.1%}")
        for k in ("as held", "tracker, no bets against", "the same, no cover"):
            f = out[k][:, 0]
            print(f"{k}: chance of beating")
            print("  " + "  ".join(f"{i} {np.mean(f > out[i][:, 0]):.0%}" for i in INDEXES) + f"  all four {np.mean([f > out[i][:, 0] for i in INDEXES], axis=0).__eq__(1).mean():.0%}")
            print("  world shares: " + "  ".join(f"{b} {np.mean((f > out['World'][:, 0])[(move >= lo) & (move < hi)]):.0%}" for b, lo, hi in BANDS))
    print("\nshare of years: " + "  ".join(f"{b} {np.mean((move >= lo) & (move < hi)):.0%}" for b, lo, hi in BANDS))
    print("betas: " + "  ".join(f"{k} {beta[n + i]:.2f}" for i, k in enumerate(INDEXES)) + f"  fund {beta[:n] @ w / 100:.2f}  tracker version {(beta[:n] @ long_only + spare) / 100:.2f}")
    for fall in (0.2, 0.35, 0.5):
        path = np.r_[np.linspace(1, 1 - fall, 63), np.full(S.DAYS - 63, 1 - fall)][None, :]
        put, cds = S.cover(path, np.ones_like(path), *terms)
        help_ = put[0, 62] + cds[0, 62]
        a1, a2 = -(beta[:n] @ w) * fall, -(beta[:n] @ long_only + spare) * fall
        print(f"crash {fall:.0%}: as held {a1 + help_:+.0f}  tracker version {a2 + help_:+.0f}, without cover {a2:+.0f}  "
              + "  ".join(f"{k} {-100 * beta[n + i] * fall:+.0f}" for i, k in enumerate(INDEXES)))


if __name__ == "__main__":
    main()
