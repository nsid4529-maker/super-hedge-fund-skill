"""Quant maths for betting: fair probabilities, expected value, Kelly sizing, ruin,
significance and risk. Plain Python, no dependencies. All odds are decimal.

Where each idea comes from:
- Overround removal: multiplicative (basic normalisation), power, and Shin
  (1993), which models the bookmaker protecting itself from insiders and so
  shades longshots more. Strumbelj (2014) found Shin's probabilities the most
  accurate for bookmaker odds.
- Kelly (1956): the stake that maximises long-run growth of the bankroll.
- Gambler's ruin: chance a bankroll hits zero before a target.
- Closing line value: the closing price of a liquid market is the best public
  estimate of the true probability, so beating it is the earliest sign of a
  real edge (results take thousands of bets to separate skill from luck).
- Sharpe tests (Lo 2002; Bailey and Lopez de Prado 2012, 2014), drawdowns,
  VaR and expected shortfall, as in the equity pod.
"""

from __future__ import annotations

import math
import random
from statistics import NormalDist, fmean, stdev

N = NormalDist()
EULER = 0.5772156649015329


# -- Level 1: probability ----------------------------------------------------

def overround(odds: list[float]) -> float:
    """Bookmaker margin: sum of implied probabilities minus 1 (0.05 = 5%)."""
    return sum(1 / o for o in odds) - 1


def fair_probs(odds: list[float], method: str = "shin") -> list[float]:
    """Implied probabilities with the margin removed.

    multiplicative: p_i = (1/o_i) / sum(1/o_j)
    power:          p_i = (1/o_i)^k with k chosen so they sum to 1
    shin:           p_i = (sqrt(z^2 + 4(1-z) q_i^2 / B) - z) / (2(1-z)), q_i = 1/o_i,
                    B = sum q_j, with z (share of insider money) chosen so they sum to 1
    """
    q = [1 / o for o in odds]
    b = sum(q)
    if method == "multiplicative" or b <= 1:
        return [x / b for x in q]
    if method == "power":
        lo, hi = 1.0, 10.0
        for _ in range(100):
            k = (lo + hi) / 2
            if sum(x ** k for x in q) > 1:
                lo = k
            else:
                hi = k
        k = (lo + hi) / 2
        p = [x ** k for x in q]
        return [x / sum(p) for x in p]
    if method == "shin":
        def probs(z):
            return [(math.sqrt(z * z + 4 * (1 - z) * x * x / b) - z) / (2 * (1 - z)) for x in q]
        lo, hi = 0.0, 0.5
        for _ in range(100):
            z = (lo + hi) / 2
            if sum(probs(z)) > 1:
                lo = z
            else:
                hi = z
        p = probs((lo + hi) / 2)
        return [x / sum(p) for x in p]
    raise ValueError(f"unknown method {method!r}")


def back_ev(p: float, odds: float, commission: float = 0.0) -> float:
    """Expected profit per 1 staked on a back bet: p*(odds-1)*(1-c) - (1-p)."""
    return p * (odds - 1) * (1 - commission) - (1 - p)


def lay_ev(p: float, odds: float, commission: float = 0.0) -> float:
    """Expected profit per 1 of lay stake: (1-p)*(1-c) - p*(odds-1)."""
    return (1 - p) * (1 - commission) - p * (odds - 1)


def clv(taken_odds: float, fair_closing_prob: float) -> float:
    """Closing line value: expected return per 1 staked if the closing fair
    probability is the truth. taken_odds * p_close - 1 (0.03 = 3% better)."""
    return taken_odds * fair_closing_prob - 1


# -- Level 8: sizing and risk ------------------------------------------------

def kelly(p: float, odds: float, commission: float = 0.0) -> float:
    """Kelly fraction of bankroll for a back bet: f = (b p - (1-p)) / b with
    b = (odds-1)(1-c), the net win per 1. Zero when there is no edge."""
    b = (odds - 1) * (1 - commission)
    return max(0.0, (b * p - (1 - p)) / b)


def kelly_growth(f: float, p: float, odds: float, commission: float = 0.0) -> float:
    """Expected log growth per bet at fraction f: p ln(1+f b) + (1-p) ln(1-f)."""
    b = (odds - 1) * (1 - commission)
    return p * math.log1p(f * b) + (1 - p) * math.log1p(-f)


def ruin_probability(bankroll: float, target: float, p_win: float) -> float:
    """Gambler's ruin with unit bets: chance of hitting 0 before `target`,
    starting at `bankroll` (both in units), winning each unit with p_win."""
    i, n = round(bankroll), round(target)
    if p_win == 0.5:
        return 1 - i / n
    r = (1 - p_win) / p_win
    return 1 - (1 - r ** i) / (1 - r ** n)


def simulate_bankroll(p: float, odds: float, fraction: float, bets: int,
                      bankroll: float = 100.0, min_stake: float = 2.0,
                      runs: int = 2000, seed: int = 0, commission: float = 0.0) -> dict:
    """Monte Carlo of staking a fixed fraction on independent bets. Ruined
    means the bankroll fell below the minimum stake."""
    rng = random.Random(seed)
    finals, ruined, dds = [], 0, []
    b = (odds - 1) * (1 - commission)
    for _ in range(runs):
        x, peak, dd = bankroll, bankroll, 0.0
        for _ in range(bets):
            s = x * fraction
            if s < min_stake:
                ruined += 1
                break
            x += s * b if rng.random() < p else -s
            peak = max(peak, x)
            dd = min(dd, x / peak - 1)
        finals.append(x)
        dds.append(dd)
    finals.sort()
    return {"median_final": finals[len(finals) // 2], "p5_final": finals[len(finals) // 20],
            "prob_loss": sum(f < bankroll for f in finals) / runs,
            "prob_ruin": ruined / runs, "median_max_drawdown": sorted(dds)[len(dds) // 2]}


def drawdown(equity: list[float]) -> tuple[float, int]:
    """Largest fall from a previous high (fraction) and longest spell below it."""
    peak, worst, run, longest = equity[0], 0.0, 0, 0
    for x in equity:
        peak = max(peak, x)
        worst = min(worst, x / peak - 1 if peak > 0 else 0.0)
        run = run + 1 if x < peak else 0
        longest = max(longest, run)
    return worst, longest


def var_es(pnl: list[float], confidence: float = 0.95) -> tuple[float, float]:
    """Historical VaR and expected shortfall, as positive losses."""
    xs = sorted(pnl)
    k = max(1, int(len(xs) * (1 - confidence)))
    return -xs[k - 1], -fmean(xs[:k])


# -- Level 2 and 10: is it luck? ------------------------------------------------

def t_stat(xs: list[float]) -> float:
    """Mean over its standard error: mean / (sd / sqrt(n))."""
    s = stdev(xs)
    return fmean(xs) / (s / math.sqrt(len(xs))) if s > 0 else math.inf


def p_value_one_sided(t: float) -> float:
    return 1 - N.cdf(t)


def bets_needed(edge: float, sd: float, t: float = 1.96) -> int:
    """Bets before an edge of `edge` per bet, with per-bet sd `sd`, reaches
    t standard errors: n = (t sd / edge)^2."""
    return math.ceil((t * sd / edge) ** 2)


def prob_false_win(tests: int, alpha: float = 0.05) -> float:
    """Chance at least one of `tests` worthless ideas passes at `alpha`."""
    return 1 - (1 - alpha) ** tests


def expected_max_sharpe(trials: int, sd: float) -> float:
    """Sharpe the luckiest of `trials` worthless ideas is expected to show."""
    if trials <= 1:
        return 0.0
    return sd * ((1 - EULER) * N.inv_cdf(1 - 1 / trials)
                 + EULER * N.inv_cdf(1 - 1 / (trials * math.e)))


def psr(xs: list[float], benchmark: float = 0.0) -> float:
    """Probabilistic Sharpe: chance the true per-bet Sharpe is above benchmark,
    allowing for skew and fat tails (long odds are very skewed)."""
    n, m, s = len(xs), fmean(xs), stdev(xs)
    sr = m / s
    z = [(x - m) / s for x in xs]
    skew = fmean([v ** 3 for v in z])
    kurt = fmean([v ** 4 for v in z])
    var = 1 - skew * sr + (kurt - 1) / 4 * sr * sr
    if var <= 0:
        var = 1 + sr * sr / 2
    return N.cdf((sr - benchmark) * math.sqrt(n - 1) / math.sqrt(var))


def dsr(xs: list[float], trials: int) -> float:
    """Deflated Sharpe: PSR against the luckiest of `trials` worthless ideas."""
    return psr(xs, expected_max_sharpe(trials, 1 / math.sqrt(len(xs) - 1)))


# -- Level 9: exchange microstructure -----------------------------------------

def spread_ticks(back: float, lay: float, ladder: list[float]) -> int:
    """Back-lay spread in Betfair ticks."""
    import bisect
    return bisect.bisect_left(ladder, lay - 1e-9) - bisect.bisect_left(ladder, back - 1e-9)


def weighted_mid_prob(back: float, lay: float, back_size: float, lay_size: float) -> float:
    """Exchange fair probability from the best prices, leaning toward the side
    with more money waiting (as a weighted mid does in an order book)."""
    pb, pl = 1 / back, 1 / lay
    w = back_size / (back_size + lay_size) if back_size + lay_size > 0 else 0.5
    return w * pl + (1 - w) * pb


def arb_ev(margin: float, stake: float, p_stale: float, p_void: float,
           lay_stake: float, lay_odds: float, p_win: float,
           commission: float) -> tuple[float, float]:
    """Expected profit and standard deviation of trying a bookmaker arb.

    Both legs fill: +stake*margin. Price gone stale: 0. Bookmaker voids the
    back bet (a "palpable error"): the lay is left unhedged, winning
    lay_stake*(1-c) if the selection loses and costing lay_stake*(lay_odds-1)
    if it wins (probability p_win).
    """
    p_ok = (1 - p_stale) * (1 - p_void)
    p_naked = (1 - p_stale) * p_void
    win, lose = lay_stake * (1 - commission), -lay_stake * (lay_odds - 1)
    outcomes = [(p_ok, stake * margin), (p_naked * (1 - p_win), win), (p_naked * p_win, lose)]
    ev = sum(p * x for p, x in outcomes)
    var = sum(p * x * x for p, x in outcomes) - ev * ev
    return ev, math.sqrt(max(var, 0.0))
