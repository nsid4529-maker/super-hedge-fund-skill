"""Screen US companies on financials, valuation and price history.

  python3 screen.py --cache DIR                    # S&P 500, writes screen.csv
  python3 screen.py --cache DIR --universe small   # $300m to $5bn, writes screen_small.csv

 It is a map of where to research, not a buy list: the rules-only version of
this (equity-pod on pod/equity-long-short) could not cover its costs. Financials and property are
left out because cash flow and debt ratios mean something different there.
Data: Yahoo Finance (unofficial). Anything that decides a trade is checked in company filings.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import statistics as st
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).parent
MEMBERS = "https://raw.githubusercontent.com/datasets/s-and-p-500-companies/main/data/constituents.csv"
LISTED = "https://raw.githubusercontent.com/rreichel3/US-Stock-Symbols/main/{0}/{0}_full_tickers.json"
YAHOO = "https://query1.finance.yahoo.com"
FIELDS = ["OperatingRevenue", "GrossProfit", "OperatingIncome", "NetIncome", "FreeCashFlow", "OperatingCashFlow", "TotalAssets",
          "InvestedCapital", "NetDebt", "OrdinarySharesNumber", "InterestExpense", "StockBasedCompensation"]
SKIP = {"Financials", "Real Estate", "Finance"}
SMALL = {"cap": (3e8, 5e9), "min_price": 5, "min_traded": 5e6}    # dollars; traded value is one day's


def get(url: str, path: Path) -> bytes:
    if path.exists():
        return path.read_bytes()
    for wait in (0, 3, 8, 20):
        time.sleep(wait)
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (paper research)"})
            data = urllib.request.urlopen(req, timeout=30).read()
            path.write_bytes(data)
            return data
        except urllib.error.HTTPError as e:
            if e.code == 404:
                break
        except OSError:
            pass
    raise OSError(f"no data from {url}")


def fundamentals(sym: str, cache: Path) -> dict[str, list[tuple[str, float]]]:
    types = ",".join([f"annual{f}" for f in FIELDS] + [f"trailing{f}" for f in FIELDS[:6]] + ["quarterlyOrdinarySharesNumber"])
    raw = get(f"{YAHOO}/ws/fundamentals-timeseries/v1/finance/timeseries/{sym}?symbol={sym}&type={types}"
              f"&period1=1500000000&period2=1900000000", cache / f"{sym}_f.json")
    out = {}
    for r in json.loads(raw)["timeseries"]["result"]:
        k = r["meta"]["type"][0]
        out[k] = [(v["asOfDate"], v["reportedValue"]["raw"]) for v in r.get(k, []) if v]
    return out


def closes(sym: str, cache: Path) -> list[float]:
    raw = get(f"{YAHOO}/v8/finance/chart/{sym}?range=2y&interval=1d&events=div", cache / f"{sym}_p.json")
    r = json.loads(raw)["chart"]["result"][0]
    return [c for c in r["indicators"]["adjclose"][0]["adjclose"] if c]


def metrics(f: dict, px: list[float]) -> dict:
    """Ratios. None where an input is missing; no guessing.

    Operating income, not EBIT: Yahoo's EBIT includes gains on investments.
    """
    def last(k):
        return f[k][-1][1] if f.get(k) else None

    def ttm(k):
        return last(f"trailing{k}") if f.get(f"trailing{k}") else last(f"annual{k}")

    def div(a, b):
        return a / b if a is not None and b else None

    def growth(k, years):
        v = f.get(f"annual{k}", [])
        if len(v) <= years or v[-1 - years][1] <= 0 or v[-1][1] <= 0:
            return None
        return (v[-1][1] / v[-1 - years][1]) ** (1 / years) - 1

    # Yahoo returns no market value or total revenue here, so value = latest share count x price.
    shares = last("quarterlyOrdinarySharesNumber") or last("annualOrdinarySharesNumber")
    cap = shares * px[-1] if shares and px else None
    debt, rev = last("annualNetDebt"), ttm("OperatingRevenue")
    if cap and (ttm("FreeCashFlow") or 0) / cap > 0.4:
        cap = None      # a share count that far off is a data error, e.g. a recent spin-off
    ev = cap + (debt or 0) if cap else None
    m = {"cap_bn": div(cap, 1e9), "rev_growth_1y": growth("OperatingRevenue", 1), "rev_growth_3y": growth("OperatingRevenue", 3),
         "gross_margin": div(ttm("GrossProfit"), rev), "ebit_margin": div(ttm("OperatingIncome"), rev),
         "gross_profit_to_assets": div(ttm("GrossProfit"), last("annualTotalAssets")),
         "roic_pretax": div(ttm("OperatingIncome"), last("annualInvestedCapital")),
         "fcf_yield": div(ttm("FreeCashFlow"), cap), "ev_ebit": div(ev, ttm("OperatingIncome")),
         "net_debt_ebit": div(debt, ttm("OperatingIncome")), "share_growth_3y": growth("OrdinarySharesNumber", 3),
         "sbc_to_rev": div(last("annualStockBasedCompensation"), last("annualOperatingRevenue")),
         "accruals": None, "margin_change_3y": None}
    ni, cfo = ttm("NetIncome"), ttm("OperatingCashFlow")
    if ni is not None and cfo is not None:
        m["accruals"] = div(ni - cfo, last("annualTotalAssets"))
    e, r = dict(f.get("annualOperatingIncome", [])), dict(f.get("annualOperatingRevenue", []))
    days = sorted(set(e) & set(r))
    if len(days) >= 4 and r[days[-1]] and r[days[-4]]:
        m["margin_change_3y"] = e[days[-1]] / r[days[-1]] - e[days[-4]] / r[days[-4]]
    if len(px) > 253:
        d = [b / a - 1 for a, b in zip(px[-253:], px[-252:])]
        m.update(price=px[-1], mom_12_1=px[-22] / px[-253] - 1, ret_1m=px[-1] / px[-22] - 1, vol=st.stdev(d) * 252 ** .5,
                 from_high=px[-1] / max(px[-252:]) - 1)
    return m


# +1: higher is better. Judged against the company's own sector.
SCORE = {"quality": {"gross_profit_to_assets": 1, "roic_pretax": 1, "accruals": -1, "net_debt_ebit": -1},
         "value": {"fcf_yield": 1, "ev_ebit": -1},
         "growth": {"rev_growth_3y": 1, "margin_change_3y": 1, "share_growth_3y": -1},
         "momentum": {"mom_12_1": 1}}


def rank(rows: list[dict]) -> None:
    for sector in {r["sector"] for r in rows}:
        group = [r for r in rows if r["sector"] == sector]
        for theme, parts in SCORE.items():
            for r in group:
                got = []
                for k, sign in parts.items():
                    v = r.get(k)
                    peers = [g[k] for g in group if g.get(k) is not None]
                    if k in ("ev_ebit", "net_debt_ebit") and (r.get("ebit_margin") or 0) <= 0:
                        got.append(0.0)      # loss-making: worst, not "cheap"
                    elif v is not None and len(peers) > 4:
                        p = sum(x < v for x in peers) / (len(peers) - 1)
                        got.append(p if sign > 0 else 1 - p)
                r[theme] = sum(got) / len(got) if got else None
    for r in rows:
        s = [r[t] for t in SCORE if r.get(t) is not None]
        r["score"] = sum(s) / len(s) if len(s) == len(SCORE) else None


def sp500(cache: Path) -> list[dict]:
    rows = csv.DictReader(io.StringIO(get(MEMBERS, cache / "members.csv").decode()))
    return [{"ticker": m["Symbol"].replace(".", "-"), "name": m["Security"], "sector": m["GICS Sector"],
             "industry": m["GICS Sub-Industry"]} for m in rows if m["GICS Sector"] not in SKIP]


def small_companies(cache: Path) -> list[dict]:
    """US companies on Nasdaq and the NYSE by size. Sectors are Nasdaq's, not GICS."""
    def number(text):
        return float(text.replace("$", "").replace(",", "") or 0)
    out = {}
    for exchange in ("nasdaq", "nyse"):
        for m in json.loads(get(LISTED.format(exchange), cache / f"{exchange}.json")):
            price = number(m["lastsale"])
            if (m["country"] == "United States" and m["sector"] and m["sector"] not in SKIP
                    and m["symbol"].isalpha() and SMALL["cap"][0] <= number(m["marketCap"]) <= SMALL["cap"][1]
                    and price >= SMALL["min_price"] and price * number(m["volume"]) >= SMALL["min_traded"]):
                out[m["symbol"]] = {"ticker": m["symbol"], "name": m["name"], "sector": m["sector"], "industry": m["industry"]}
    return list(out.values())


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--universe", choices=["sp500", "small"], default="sp500")
    ap.add_argument("--cache", type=Path, required=True)
    a = ap.parse_args()
    a.cache.mkdir(parents=True, exist_ok=True)
    members = (sp500 if a.universe == "sp500" else small_companies)(a.cache)

    def one(m):
        try:
            return {**m, **metrics(fundamentals(m["ticker"], a.cache), closes(m["ticker"], a.cache))}
        except (OSError, KeyError, IndexError, TypeError) as e:
            print(f"{m['ticker']}: skipped ({e!r})")
    with ThreadPoolExecutor(6) as pool:
        rows = [r for r in pool.map(one, members) if r]
    rank(rows)
    rows.sort(key=lambda r: r["score"] if r["score"] is not None else -1, reverse=True)
    cols = list(dict.fromkeys(k for r in rows for k in r))
    with open(HERE / ("screen.csv" if a.universe == "sp500" else "screen_small.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, cols, lineterminator="\n")
        w.writeheader()
        w.writerows({k: round(v, 4) if isinstance(v, float) else v for k, v in r.items()} for r in rows)
    print(f"{len(rows)} companies of {len(members)}; {sum(r['score'] is not None for r in rows)} scored")


if __name__ == "__main__":
    main()
