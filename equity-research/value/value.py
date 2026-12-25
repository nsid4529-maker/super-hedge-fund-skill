"""Monte Carlo of intrinsic value, one company at a time, plus the checks around it.

  python3 equity-research/value/value.py --prices DIR     # writes results.csv and results.json

Fundamentals only: share prices are used to compare with the value, never to set it. The ranges in inputs.csv are
judgements anchored on company history, guidance and peers; `basis` gives the reason for each company's.

One trial: sales grow at `y1`, then `growth` in years 2 to 4, then fade in a straight line to the terminal rate in year 10.
Margins move from today's to the long-run draw by year 5. New sales need capital at `sales_to_capital`. Recession, a
company-specific event, share issuance and distress are separate scenarios. Share pay counts as a cost throughout.
"""
from __future__ import annotations

import argparse
import csv
import json
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from pathlib import Path

import numpy as np
from scipy import optimize, special, stats

HERE = Path(__file__).parent
SEED, TRIALS, YEARS = 20261221, 50000, 10
DRIVERS = ["y1", "growth", "margin", "sales_to_capital", "roic_end"]
LABEL = {"y1": "growth in year 1", "growth": "growth in years 2-4", "margin": "long-run margin", "sales_to_capital": "capital needed to grow",
         "roic_end": "long-run return on capital", "g_end": "terminal growth", "issue": "share issuance", "tax": "tax", "recession": "recession",
         "event": "company event", "dilution": "large share issue", "distress": "distress"}
CORR = np.eye(5)
for i, j, r in ((0, 1, .5), (0, 2, .2), (1, 2, .35), (1, 3, -.25), (2, 4, .4)):
    CORR[i, j] = CORR[j, i] = r
G_END = (.015, .025, .035)      # terminal growth: under a long-run nominal GDP growth of about 4%
ISSUE = (-.002, .002, .008)     # a year, beyond share pay, which is already a cost
TAX = (-.03, 0.0, .03)         # around each company's own rate
RECESSION = .5                  # chance of one in the next five years


TEXT = {"ticker", "name", "set", "currency", "event", "basis", "quality", "balance", "moat", "breaks"}


def pert(u: np.ndarray, low: float, mode: float, high: float) -> np.ndarray:
    """A bounded, possibly skewed distribution: a smooth curve from low to high that peaks at mode."""
    if not low < high or not low <= mode <= high:
        raise ValueError(f"need low <= mode <= high, got {low}, {mode}, {high}")
    a, b = 1 + 4 * (mode - low) / (high - low), 1 + 4 * (high - mode) / (high - low)
    return low + special.betaincinv(a, b, u) * (high - low)


def read(path: Path = HERE / "inputs.csv") -> list[dict]:
    out = []
    with path.open() as f:
        for r in csv.DictReader(f):
            c = {k: v if k in TEXT else float(v) for k, v in r.items()}
            for d in DRIVERS:
                scale = 1 if d == "sales_to_capital" else 100
                c[d] = tuple(c.pop(f"{d}_{x}") / scale for x in ("low", "mode", "high"))
            for k in ("recession_sales", "recession_margin", "dilution_size", "event_sales"):
                c[k] /= 100
            out.append(c)
    return out


def dcf(c: dict, x: dict, disc: float) -> tuple[np.ndarray, np.ndarray]:
    """Value per share and the share of business value that comes after year 10. `x` holds arrays of drawn drivers."""
    n = len(x["y1"])
    sales, base, value = np.full(n, c["revenue_bn"]), np.full(n, c["revenue_bn"]), np.zeros(n)
    after_event = 1 + x["event"] * c["event_sales"]
    for t in range(1, YEARS + 1):
        g = x["y1"] if t == 1 else x["growth"] if t <= 4 else x["growth"] + (x["g_end"] - x["growth"]) * (t - 4) / (YEARS - 4)
        grown = base * (1 + g)
        since = t - x["recession"]                               # 0 in the recession year; it never comes when recession is 99
        hit = np.where(since == 0, 1.0, np.where(since == 1, .5, 0.0))
        level = np.where(t >= 2, after_event, 1.0)
        sales = grown * level * (1 + hit * c["recession_sales"])
        margin = c["margin_now"] + (x["margin"] - c["margin_now"]) * min((t - 1) / 4, 1)
        margin = margin * np.where(t >= 2, 1 + .5 * x["event"] * c["event_sales"], 1.0) + hit * c["recession_margin"]
        profit = sales * margin
        cash = profit - np.maximum(profit, 0) * (c["tax"] + x["tax"]) - np.maximum(grown - base, 0) * level / x["sales_to_capital"]
        value += cash / (1 + disc) ** (t - .5)
        base = grown
    end_margin = x["margin"] * (1 + .5 * x["event"] * c["event_sales"])
    after = base * after_event * (1 + x["g_end"]) * end_margin * (1 - c["tax"] - x["tax"]) * (1 - x["g_end"] / x["roic_end"])
    terminal = after / (disc - x["g_end"]) / (1 + disc) ** (YEARS - .5)
    equity = np.maximum(value + terminal + c["net_cash_bn"] - c["minority_bn"], 0)
    equity = equity * np.where(x["distress"] > 0, .2, 1.0)
    shares = c["shares_m"] * (1 + x["issue"]) ** 5 * (1 + x["dilution"] * c["dilution_size"])
    return equity * 1000 / shares, terminal / np.where(np.abs(value + terminal) > 1e-9, value + terminal, np.nan)


def draw(c: dict, n: int, seed: int) -> dict:
    rng = np.random.default_rng(seed)
    u = special.ndtr(rng.standard_normal((n, 5)) @ np.linalg.cholesky(CORR).T)
    x = {d: pert(u[:, i], *c[d]) for i, d in enumerate(DRIVERS)}
    x["g_end"], x["issue"], x["tax"] = (pert(rng.random(n), *r) for r in (G_END, ISSUE, TAX))
    x["recession"] = np.where(rng.random(n) < RECESSION, rng.integers(1, 6, n), 99)
    for k in ("event", "dilution", "distress"):
        x[k] = (rng.random(n) < c[f"{k}_chance"]).astype(float)
    return x


def middle(c: dict, **over) -> dict:
    """Every driver at its most likely value, with no scenario."""
    x = {d: c[d][1] for d in DRIVERS} | {"g_end": G_END[1], "issue": ISSUE[1], "tax": 0, "recession": 99, "event": 0, "dilution": 0, "distress": 0} | over
    return {k: np.array([float(v)]) for k, v in x.items()}


def reverse(c: dict, price: float) -> dict:
    """What today's price needs: growth with margin as expected, then margin with growth as expected."""
    def solve(key, low, high):
        f = lambda v: dcf(c, middle(c, **{key: v}), c["discount"])[0][0] - price
        return optimize.brentq(f, low, high) if f(low) * f(high) < 0 else None

    def ten_year(g):
        level = 1 + c["y1"][1]
        for t in range(2, YEARS + 1):
            level *= 1 + (g if t <= 4 else g + (G_END[1] - g) * (t - 4) / (YEARS - 4))
        return level ** (1 / YEARS) - 1
    g = solve("growth", -.6, 1.5)
    return {"implied_growth": g, "implied_sales_10y": None if g is None else ten_year(g), "expected_sales_10y": ten_year(c["growth"][1]),
            "implied_margin": solve("margin", .0005, 1.2)}


def simulate(c: dict, price: float, n: int = TRIALS, seed: int = SEED) -> dict:
    x = draw(c, n, seed)
    v, tail = dcf(c, x, c["discount"])
    p = np.percentile(v, [5, 25, 50, 75, 95])
    cor = {k: 0.0 if np.ptp(a) == 0 else stats.spearmanr(a, v)[0] ** 2 for k, a in x.items() if k != "recession"}
    cor["recession"] = stats.spearmanr(x["recession"] < 99, v)[0] ** 2
    top = sorted(cor.items(), key=lambda kv: -kv[1])[:3]
    out = {"price": price, **dict(zip(("p5", "p25", "median", "p75", "p95"), p)), "above": (v > price).mean(), "below30": (v <= .7 * price).mean(),
           "margin_of_safety": 1 - price / max(p[2], price / 100), "gap": p[2] / price - 1, "terminal": np.median(tail),
           "drivers": [(LABEL[k], s / sum(cor.values())) for k, s in top]}
    for k, d in (("low_rate", -.01), ("high_rate", .01)):
        out[k] = np.median(dcf(c, x, c["discount"] + d)[0])
    few = {k: a[:4000] for k, a in x.items()}
    f = lambda d: np.median(dcf(c, few, d)[0]) - price
    out["implied_return"] = optimize.brentq(f, G_END[2] + .005, .4) if f(G_END[2] + .005) > 0 > f(.4) else None
    for k, chosen in (("recession", x["recession"] < 99), ("event", x["event"] > 0), ("dilution", x["dilution"] > 0), ("distress", x["distress"] > 0)):
        out[f"if_{k}"] = np.median(v[chosen]) if chosen.sum() > 30 else None
    return out | reverse(c, price)


def load_price(path: Path) -> tuple[list[int], np.ndarray, float]:
    r = json.loads(path.read_text())["chart"]["result"][0]
    pairs = [(t, a) for t, a in zip(r["timestamp"], r["indicators"]["adjclose"][0]["adjclose"]) if a]
    return [t for t, _ in pairs], np.array([a for _, a in pairs]), [q for q in r["indicators"]["quote"][0]["close"] if q][-1]


def weekly(path: Path) -> dict[int, float]:
    days, price, _ = load_price(path)
    return {(t // 86400 + 3) // 7: p for t, p in zip(days, price)}


def factors(path: Path, folder: Path) -> dict:
    """Risk context only: five years of weekly returns against market, size, value and quality fund returns."""
    s = {k: weekly(folder / f"{k}.json") for k in ("SPY", "IWM", "IVE", "IVW", "QUAL")} | {"own": weekly(path)}
    weeks = sorted(set.intersection(*(set(v) for v in s.values())))[-261:]
    r = {k: np.diff(np.log([v[w] for w in weeks])) for k, v in s.items()}
    x = np.column_stack([np.ones(len(weeks) - 1), r["SPY"], r["IWM"] - r["SPY"], r["IVE"] - r["IVW"], r["QUAL"] - r["SPY"]])
    b = np.linalg.lstsq(x, r["own"], rcond=None)[0]
    _, price, _ = load_price(path)
    fall = price / np.maximum.accumulate(price) - 1
    return {"weeks": len(weeks) - 1, **dict(zip(("market", "size", "value_factor", "quality_factor"), b[1:])),
            "r2": 1 - np.var(r["own"] - x @ b) / np.var(r["own"]), "worst_fall": fall.min(), "fall_now": fall[-1]}


def peer_fit(rows: list[dict], own: dict) -> dict | None:
    """Regress log(enterprise value / operating profit) on growth, return on capital and debt, leaving the company out."""
    def features(r):
        return [1, np.clip(r["growth"], -.2, .6), np.clip(r["roic"], 0, 1), np.clip(r["debt"], -3, 6)]
    use = [r for r in rows if r["ticker"] != own["ticker"] and 0 < r["multiple"] < 100]
    if len(use) < 8 or not own["multiple"] > 0:
        return None
    x, y = np.array([features(r) for r in use]), np.log([r["multiple"] for r in use])
    b = np.linalg.lstsq(x, y, rcond=None)[0]
    fair = np.exp(np.array(features(own)) @ b)
    return {"n": len(use), "r2": 1 - ((y - x @ b) ** 2).sum() / ((y - y.mean()) ** 2).sum(), "multiple": own["multiple"], "fitted": fair,
            "residual": own["multiple"] / fair - 1}


def read_peers() -> dict[str, list[dict]]:
    groups: dict[str, list[dict]] = {}
    for path in (HERE.parent / "screen.csv", HERE / "peers_financial.csv"):
        with path.open() as f:
            for r in csv.DictReader(f):
                keys = ("ev_ebit", "rev_growth_3y", "roic_pretax", "net_debt_ebit")
                if all(r[k] for k in keys):
                    m, g, q, d = (float(r[k]) for k in keys)
                    groups.setdefault(r["sector"], []).append({"ticker": r["ticker"], "multiple": m, "growth": g, "roic": q, "debt": d})
    return groups


def typical() -> dict:
    """The same method on a made-up company with the middle figures of the screened S&P 500 companies: does it call
    everything dear? Capital needs and returns are assumed."""
    with (HERE.parent / "screen.csv").open() as f:
        rows = [r for r in csv.DictReader(f) if r["ev_ebit"] and r["rev_growth_3y"] and r["ebit_margin"] and float(r["ev_ebit"]) > 0]
    multiple, growth, margin = (float(np.median([float(r[k]) for r in rows])) for k in ("ev_ebit", "rev_growth_3y", "ebit_margin"))
    c = {"revenue_bn": 1.0, "margin_now": margin, "shares_m": 1000.0, "net_cash_bn": 0.0, "minority_bn": 0.0, "tax": .21, "recession_sales": 0.0,
         "recession_margin": 0.0, "event_sales": 0.0, "dilution_size": 0.0, "y1": (0, growth, 1), "growth": (0, growth, 1),
         "margin": (0, margin, 1), "sales_to_capital": (1, 2, 3), "roic_end": (.1, .2, .3)}
    price = multiple * margin
    return {"companies": len(rows), "multiple": multiple, "growth": growth, "margin": margin} | {
        f"gap_{d:.3f}": float(dcf(c, middle(c), d)[0][0] / price - 1) for d in (.085, .095, .105, .115)} | {
        "implied_return": optimize.brentq(lambda d: dcf(c, middle(c), d)[0][0] - price, .04, .3)}


def how_often(value: float, seen: list[float]) -> float | None:
    return None if not seen or value is None else sum(s >= value for s in seen) / len(seen)


def rank(rows: list[dict]) -> list[dict]:
    """Best first: average place on margin of safety, chance of being worth 30% less than the price, and confidence."""
    for r in rows:
        r["spread"] = (r["p75"] - r["p25"]) / max(r["median"], r["price"] / 100)
    for key, best_high in (("margin_of_safety", True), ("below30", False), ("spread", False)):
        order = sorted(rows, key=lambda r: -r[key] if best_high else r[key])
        for i, r in enumerate(order):
            r.setdefault("places", []).append(i + 1)
    return sorted(rows, key=lambda r: sum(r.pop("places")))


SECTOR = {"BKNG": "Consumer Discretionary", "TPR": "Consumer Discretionary", "DECK": "Consumer Discretionary", "LMT": "Industrials", "EME": "Industrials",
          "MCK": "Health Care", "LLY": "Health Care", "CF": "Materials", "GOOG": "Communication Services", "ICE": "Payments and exchanges",
          "V": "Payments and exchanges", "MLM": "Materials", "TSCO": "Consumer Discretionary", "TRV": "Insurance", "SKYD": "Communication Services"}


def assess(c: dict, prices: Path, history: list[dict], all_firms: list[float], peers: dict) -> dict:
    t, path = c["ticker"], prices / f"{c['ticker']}.json"
    price = load_price(path)[2]
    r = {"ticker": t, "name": c["name"], "set": c["set"], "currency": c["currency"], "discount": c["discount"],
         **{k: c[k] for k in ("quality", "balance", "moat", "breaks", "event")}} | simulate(c, price)
    double = simulate(c, price, 2 * TRIALS, SEED + 1)
    r["stable"] = max(abs(double[k] - r[k]) for k in ("p5", "p25", "median", "p75", "p95")) / price
    own = [h for h in history if h["ticker"] == t]
    sales = [(int(h["year"]), float(h["sales_bn"])) for h in own]
    r["own_windows"] = [(s1 / s0) ** (1 / (y1 - y0)) - 1 for y0, s0 in sales for y1, s1 in sales if y1 - y0 == (10 if len(sales) > 12 else 3)]
    r["own_years"] = 10 if len(sales) > 12 else 3
    r["often_own"] = how_often(r["implied_sales_10y"], r["own_windows"])
    r["often_all"] = how_often(r["implied_sales_10y"], all_firms)
    margins = [float(h["margin"]) for h in own if h["margin"]]
    r["margin_years"], r["often_margin"] = len(margins), how_often(r["implied_margin"], margins)
    r["factors"] = factors(path, prices)
    ebit = c["revenue_bn"] * c["margin_now"]
    ev = price * c["shares_m"] / 1000 - c["net_cash_bn"] + c["minority_bn"]
    growth = (sales[-1][1] / sales[-4][1]) ** (1 / 3) - 1 if len(sales) > 3 else None
    capital = next((float(h["capital_bn"]) for h in reversed(own) if h["capital_bn"]), None)
    if growth is not None and capital:
        r["peers"] = peer_fit(peers.get(SECTOR.get(t, "Information Technology"), []),
                              {"ticker": t, "multiple": ev / ebit, "growth": growth, "roic": ebit / capital, "debt": -c["net_cash_bn"] / ebit})
    spread = (r["p75"] - r["p25"]) / max(r["median"], price / 100)
    r["confidence"] = "low" if len(margins) < 5 or spread > .5 else "high" if spread < .25 and len(margins) >= 10 else "medium"
    return r


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--prices", type=Path, required=True, help="folder of saved Yahoo ten-year daily chart files, TICKER.json")
    a = ap.parse_args()
    with (HERE / "history.csv").open() as f:
        history = list(csv.DictReader(f))
    with (HERE / "base_rates.csv").open() as f:
        all_firms = [float(r["sales_growth_a_year"]) for r in csv.DictReader(f)]
    peers = read_peers()
    with ProcessPoolExecutor() as pool:
        out = list(pool.map(partial(assess, prices=a.prices, history=history, all_firms=all_firms, peers=peers), read()))
    out = rank(out)
    usual = typical()
    for r in out:
        r["typical_gap"] = usual[f"gap_{r['discount']:.3f}"]
    (HERE / "results.json").write_text(json.dumps({"typical": usual, "companies": out}, indent=1, default=float) + "\n")
    keys = ["ticker", "set", "currency", "price", "p5", "p25", "median", "p75", "p95", "above", "below30", "margin_of_safety", "typical_gap",
            "terminal", "low_rate", "high_rate", "implied_sales_10y", "expected_sales_10y", "often_all", "implied_margin", "often_margin", "spread", "confidence",
            "implied_return", "stable"]
    with (HERE / "results.csv").open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(keys)
        w.writerows([[f"{r[k]:.5g}" if isinstance(r[k], float) else r[k] for k in keys] for r in out])


if __name__ == "__main__":
    main()
