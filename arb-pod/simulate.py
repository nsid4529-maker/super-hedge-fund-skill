"""Simulated year of the takeover strategy, against leaving the money in cash.

  python3 simulate.py [--runs 4000]

REAL inputs: 57 UK firm offers in 2025 (Davis Polk); 9% of offers raised (Davis Polk);
the falls that 11 live UK targets would suffer if their bids collapsed (deals.csv, 21 Dec
2026 prices); stamp duty; 4% cash; US funds' +0.5% a year over cash since 2021, after fees.
ASSUMED inputs: everything else marked below. The buying rule is arb.evaluate, unchanged.

The unknown that matters most is who is right about risk when a gap is wide:
  market  a wide gap means the deal really is that risky; no free money beyond what funds earn
  half    the truth is halfway between
  mine    the collapse chances in arb.FAIL are right and the extra gap is profit
"""
from __future__ import annotations

import argparse
import math
import random
import statistics as st
from datetime import timedelta

import arb

OFFERS = 57
ELIGIBLE = 0.70        # ASSUMED share that is recommended, all cash and big enough to trade
CONTESTED = 0.25       # ASSUMED share with a serious regulatory question
MAIN_MARKET = 0.60     # ASSUMED share that pays stamp duty
GAP_MEDIAN = 0.022     # US first-day gaps after 2001: 1.74% to 2.63% (Jetley and Ji 2010)
GAP_SPREAD = 0.80      # ASSUMED; puts one gap in ten above about 6%
DAYS_MEDIAN = 150      # ASSUMED time to completion
DAYS_SPREAD = 0.40     # ASSUMED
FALLS = [0.434, 0.265, 0.333, 0.281, 0.291, 0.189, 0.417, 0.337, 0.286, 0.348, 0.238]
FUND_EDGE = 0.005 + 0.013   # funds' excess over cash plus an ASSUMED 1.3% a year in fees
YEAR = 365
WORLDS = {"market": 1.0, "half": 0.5, "mine": 0.0}


def make_deals(rng: random.Random, weight: float) -> list[dict]:
    """One year of offers. `weight` is how far the market, not arb.FAIL, is right about risk."""
    out = []
    for _ in range(sum(rng.random() < ELIGIBLE for _ in range(OFFERS))):
        risk = "contested" if rng.random() < CONTESTED else "new"
        gap = GAP_MEDIAN * math.exp(rng.gauss(0, GAP_SPREAD))
        days = max(30, round(DAYS_MEDIAN * math.exp(rng.gauss(0, DAYS_SPREAD))))
        fall = rng.choice(FALLS)
        need = (1 + arb.CASH_RATE + FUND_EDGE) ** (days / YEAR) - 1
        lift = arb.RAISE_CHANCE * arb.RAISE_SIZE * (1 + gap)
        implied = min(max((gap + lift - need) / (gap + fall), 0.005), 0.9)
        p = weight * implied + (1 - weight) * arb.FAIL[risk]
        u = rng.random()
        failed = u < p
        raised = not failed and rng.random() < arb.RAISE_CHANCE / (1 - p)
        out.append(dict(day=rng.randrange(YEAR), days=days, gap=gap, fall=fall, risk=risk,
                        main=rng.random() < MAIN_MARKET, value=rng.choice([1e7, 2e6, 1e5]),
                        failed=failed, raised=raised, end=rng.uniform(0.3, 1.0) if failed else 1.0))
    return sorted(out, key=lambda d: d["day"])


def passes(d: dict) -> tuple[bool, float]:
    deal = arb.Deal("X", "X", 100 * (1 + d["gap"]), True, True, d["main"], d["risk"],
                    arb.START + timedelta(days=d["days"]), 100 * (1 - d["fall"]), arb.START)
    e = arb.evaluate(deal, 100, d["value"], arb.START)
    return e["reject"] == "", e["cost_p"]


def year(deals: list[dict], monthly: float = 0.0, everything: bool = False,
         bank: float = arb.BANK, fee: float = 0.0) -> dict:
    daily = (1 + arb.CASH_RATE) ** (1 / YEAR)
    cash = bench = bank
    open_, bought, failed = [], 0, 0
    todo = list(deals)
    for day in range(YEAR + 1):
        if day:
            cash *= daily
            bench *= daily
            if monthly and day % 30 == 0 and day <= 330:   # 11 top-ups after the first deposit
                cash += monthly
                bench += monthly
        for pos in [p for p in open_ if p["closes"] <= day]:
            cash += pos["proceeds"]
            open_.remove(pos)
        while todo and todo[0]["day"] == day:
            d = todo.pop(0)
            ok, cost_p = passes(d)
            size = (cash + sum(p["cost"] for p in open_)) * arb.MAX_WEIGHT
            if not (ok or everything) or cash < size + fee:
                continue
            cash -= size + fee
            shares = size / cost_p
            slip = arb.slippage(d["value"])
            if d["failed"]:
                paid = 100 * (1 - d["fall"]) * (1 - slip)
            else:
                paid = 100 * (1 + d["gap"]) * (1 + (arb.RAISE_SIZE if d["raised"] else 0))
            wait = d["days"] * d["end"] + (0 if d["failed"] else arb.PAY_DAYS)
            open_.append(dict(cost=size, bought=day, closes=day + math.ceil(wait), wait=wait,
                              proceeds=shares * paid - (fee if d["failed"] else 0),
                              mark=shares * 100, full=shares * 100 * (1 + d["gap"])))
            bought += 1
            failed += d["failed"]
    # Deals still open are valued on a straight line from today's price to the offer.
    value = cash + sum(p["mark"] + (p["full"] - p["mark"]) * min((YEAR - p["bought"]) / p["wait"], 1)
                       for p in open_)
    return dict(gain=value - bench, value=value, bench=bench, bought=bought, failed=failed)


def summary(rows: list[dict]) -> str:
    g = sorted(r["gain"] for r in rows)
    q = lambda p: g[round(p * (len(g) - 1))]
    v = sorted(r["value"] for r in rows)
    return (f"cash £{rows[0]['bench']:.2f} | end: mean £{st.mean(v):.2f}, middle £{st.median(v):.2f}, "
            f"5-95% £{v[round(.05*(len(v)-1))]:.2f} to £{v[round(.95*(len(v)-1))]:.2f} | vs cash: mean {st.mean(g):+.2f} "
            f"(s.e. {st.stdev(g)/len(g)**.5:.2f}), 5-95% {q(.05):+.2f} to {q(.95):+.2f} | "
            f"behind cash {sum(x < -1e-9 for x in g)/len(g):.0%} | deals {st.mean(r['bought'] for r in rows):.1f}, "
            f"collapses {st.mean(r['failed'] for r in rows):.2f}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=4000)
    a = ap.parse_args()
    for world, w in WORLDS.items():
        years = [make_deals(random.Random(i), w) for i in range(a.runs)]
        flat = [d for y in years for d in y]
        chosen = [d for d in flat if passes(d)[0]]
        print(f"\n== {world}: {len(flat)/a.runs:.0f} eligible offers a year, collapse rate {st.mean(d['failed'] for d in flat):.1%}; "
              f"rule accepts {len(chosen)/len(flat):.0%}, of which {st.mean(d['failed'] for d in chosen):.1%} collapse")
        for name, kw in {"£100, rule": {}, "£100, buy every deal": dict(everything=True),
                         "£100 + £100 a month, rule": dict(monthly=100)}.items():
            print(f"{name}: {summary([year(y, **kw) for y in years])}")
        for bank in (100, 1000, 10000, 50000):
            base = [year(y, bank=bank) for y in years]
            fee = [year(y, bank=bank, fee=3) for y in years]
            print(f"£{bank}: mean vs cash {st.mean(r['gain'] for r in base):+.2f} with no commission, "
                  f"{st.mean(r['gain'] for r in fee):+.2f} at £3 a trade")


if __name__ == "__main__":
    main()
