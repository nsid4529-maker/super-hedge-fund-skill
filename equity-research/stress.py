"""Company-specific stress test: what the Share Fund loses when something goes wrong at one holding, or at linked ones,
while the market does nothing.

  python3 stress.py --cache DIR

"Own move" is a share's return less its beta times world shares, so market falls are taken out. The worst one-day and
one-month own moves come from the last ten years of real prices (fewer for SKYD's current business). Scenario shocks are
judgements. Losses are shares of the whole fund, at target weights, before the crash cover, which would not pay out.
Needs numpy.
"""
from __future__ import annotations

import argparse
import csv
from pathlib import Path

import numpy as np

import ledger as L
import simulate as S

SCENARIOS = {       # price moves, invented to be severe but possible
    "Weight-loss drugs disappoint": {"LLY": -0.40, "MCK": -0.20},
    "AI replaces travel search and accounting software": {"BKNG": -0.40, "INTU": -0.45},
    "AI building boom stops": {"EME": -0.45, "INTC": -0.35},
    "AI boom accelerates": {"INTC": 0.60, "INTU": -0.25},
    "US card fees capped by law": {"V": -0.30},
    "Shoppers cut back": {"TPR": -0.40, "DECK": -0.45, "BKNG": -0.25},
    "Defence contracts cancelled": {"LMT": -0.35},
    "Skydance squeezed": {"SKYD": 2.00},
    "All three bets against jump": {"SKYD": 1.00, "INTC": 0.50, "MLM": 0.25},
    "Skydance and Martin Marietta bid for": {"SKYD": 0.60, "MLM": 0.40},
    "Accounting fraud at Booking": {"BKNG": -0.80},
}
JUMP_CHANCE = 0.04      # a year, for each holding: assumed
JUMP_LONG, JUMP_SHORT = -0.50, 1.00


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", type=Path, required=True)
    ap.add_argument("--runs", type=int, default=200000)
    a = ap.parse_args()
    with (S.HERE / "portfolio.csv").open() as f:
        picks = [p for p in csv.DictReader(f) if not p["exit_decided"]]
    names = [p["ticker"] for p in picks]
    w = np.array([float(p["weight_pct"]) * (1 if p["side"] == "long" else -1) for p in picks])
    r, _ = S.history(a.cache, names + [L.WORLD], np.random.default_rng(1))
    world, r = r[:, -2], r[:, :-2]
    beta = np.array([np.cov(r[:, i], world)[0, 1] / world.var(ddof=1) for i in range(len(names))])
    own = r - beta * world[:, None]
    month = np.exp(np.lib.stride_tricks.sliding_window_view(np.log1p(np.maximum(own, -0.99)), 21, axis=0).sum(-1)) - 1

    print("Worst own move against us in ten years, and the cost to the fund:")
    rows = []
    for i, t in enumerate(names):
        bad = (lambda x: x.min()) if w[i] > 0 else (lambda x: x.max())
        rows.append((abs(w[i] * bad(month[:, i])), t, w[i], bad(own[:, i]), bad(month[:, i])))
    for loss, t, size, d, m in sorted(rows, reverse=True):
        print(f"  {t:5} {size:+.0f}%  worst day {d:+.0%} ({-abs(size * d):.1f}%)  worst month {m:+.0%} ({-loss:.1f}%)")
    losses = sorted((x[0] for x in rows), reverse=True)
    print(f"  the three worst months at once {-sum(losses[:3]):.1f}%, all {len(losses)} at once {-sum(losses):.1f}%")

    print("Scenarios, market flat:")
    for name, moves in SCENARIOS.items():
        print(f"  {name:52} {sum(w[names.index(t)] * x for t, x in moves.items()):+.1f}%")
    print(f"Every long halves: {-w[w > 0].sum() / 2:.0f}%. Largest single loss if a long goes to zero: {-w.max():.0f}%. "
          f"A short has no limit: Skydance tripling costs {abs(w[names.index('SKYD')]) * 2:.0f}%.")

    rng = np.random.default_rng(3)
    idx = (rng.integers(0, len(own), (a.runs // 10, 12))[:, :, None] + np.arange(21)).reshape(a.runs // 10, -1) % len(own)
    end = np.zeros((a.runs // 10, len(names)))
    for i in range(len(names)):
        x = own[:, i]
        end[:, i] = np.exp(np.log1p(np.maximum(x, -0.99))[idx].sum(1))
    end = end / end.mean(0) - 1
    calm = end @ w
    hit = rng.random(end.shape) < JUMP_CHANCE
    size = np.where(w > 0, JUMP_LONG, JUMP_SHORT)
    shocked = np.where(hit, (1 + end) * (1 + size) - 1, end) @ w
    print(f"One year of company-specific moves alone, {len(end)} years, average removed:")
    for label, v in (("as in the last ten years", calm), (f"plus a {JUMP_CHANCE:.0%} yearly chance of disaster at each", shocked)):
        p = np.percentile(v, [1, 5])
        print(f"  {label:50} avg {v.mean():+.1f}%  1 in 20 {p[1]:+.0f}%  1 in 100 {p[0]:+.0f}%  lose 12%+ {np.mean(v <= -12):.1%}  20%+ {np.mean(v <= -20):.1%}  30%+ {np.mean(v <= -30):.2%}")


if __name__ == "__main__":
    main()
