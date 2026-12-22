"""Prices for the fund's crash cover: put options and credit default swaps (CDS). Pretend money only.

A put is priced with Black-Scholes, including dividends, from the share's real close and the latest implied volatility in
marks.csv. A CDS index is priced from the latest quoted spread in marks.csv, using a constant chance of default.
Neither is a dealer's quote: both are estimates, and only as fresh as marks.csv.
"""
from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import date
from math import erf, exp, log, sqrt
from pathlib import Path

RATE = 0.04                 # US interest rate, assumed
DIVIDEND_YIELD = 0.012      # S&P 500, assumed
SKEW = 0.45                 # extra volatility per 1.00 the strike sits below the price, assumed (no free quotes by strike)
RECOVERY = 0.4              # the usual assumption for investment-grade CDS
ROLL = 0.0013               # a year. A new CDS series starts about 6.5bp wider every six months, which a buyer loses with time
PUT_COST = 0.015            # of the premium, each way: half the spread plus the currency fee, assumed
CDS_COST = 0.0001           # of spread, each way: 1bp, the calm-market end of a 1 to 2bp spread
STALE_DAYS = 8


@dataclass
class Hedge:
    id: str
    kind: str               # put or cds
    underlying: str         # price ticker for a put; marks.csv series for a cds
    volatility: str         # marks.csv series for a put, else empty
    size_pct: float         # shares or debt covered, as a share of the fund
    strike_pct: float       # put strike as a share of the price on the day it fills
    expiry: date
    decided: date
    exit_decided: date | None = None
    entry_date: date | None = None
    exit_date: date | None = None
    units: float = 0.0      # shares covered (put) or dollars covered (cds)
    strike: float = 0.0
    entry_spread: float = 0.0
    entry_value: float = 0.0
    flows: float = 0.0      # everything paid and received, in pounds

    @property
    def open(self) -> bool:
        return self.entry_date is not None and self.exit_date is None


def read_hedges(path: Path) -> list[Hedge]:
    if not path.exists():
        return []
    with path.open() as f:
        out = [Hedge(r["id"], r["kind"], r["underlying"], r["volatility"], float(r["size_pct"]), float(r["strike_pct"] or 0) / 100,
                     date.fromisoformat(r["expiry"]), date.fromisoformat(r["decided"]),
                     date.fromisoformat(r["exit_decided"]) if r["exit_decided"] else None) for r in csv.DictReader(f)]
    for h in out:
        if h.kind not in ("put", "cds"):
            raise ValueError(f"{h.id}: kind must be put or cds")
    return out


def read_marks(path: Path) -> dict[str, dict[date, float]]:
    out: dict[str, dict[date, float]] = {}
    if path.exists():
        with path.open() as f:
            for r in csv.DictReader(f):
                out.setdefault(r["series"], {})[date.fromisoformat(r["date"])] = float(r["value"])
    return out


def latest(marks: dict[date, float], day: date) -> tuple[date, float]:
    """The newest mark on or before this day."""
    known = [d for d in marks if d <= day]
    if not known:
        raise ValueError(f"no mark on or before {day}")
    return max(known), marks[max(known)]


def normal(x: float) -> float:
    return 0.5 * (1 + erf(x / sqrt(2)))


def put(spot: float, strike: float, years: float, volatility: float) -> float:
    """Black-Scholes put with a dividend yield."""
    if years <= 0:
        return max(strike - spot, 0.0)
    d1 = (log(spot / strike) + (RATE - DIVIDEND_YIELD + volatility ** 2 / 2) * years) / (volatility * sqrt(years))
    d2 = d1 - volatility * sqrt(years)
    return strike * exp(-RATE * years) * normal(-d2) - spot * exp(-DIVIDEND_YIELD * years) * normal(-d1)


def strike_volatility(at_the_money: float, spot: float, strike: float) -> float:
    return max(at_the_money + SKEW * (1 - strike / spot), 0.05)


def annuity(spread: float, years: float) -> float:
    """Today's value of 1 a year paid until expiry or default."""
    drop = RATE + spread / (1 - RECOVERY)
    return (1 - exp(-drop * max(years, 0))) / drop


def value(h: Hedge, day: date, prices: dict, marks: dict) -> float:
    """Dollar value if closed today, before costs."""
    years = (h.expiry - day).days / 365
    if h.kind == "put":
        spot = prices[h.underlying].on(day)
        vol = latest(marks[h.volatility], day)[1]
        return h.units * put(spot, h.strike, years, strike_volatility(vol, spot, h.strike))
    held = (day - h.entry_date).days / 365
    spread = latest(marks[h.underlying], day)[1] - ROLL * held
    return h.units * (spread - h.entry_spread) * annuity(spread, years)


def cost(h: Hedge, day: date, dollars: float) -> float:
    """Dollar cost of trading in or out."""
    if h.kind == "put":
        return dollars * PUT_COST
    return h.units * CDS_COST * annuity(h.entry_spread, (h.expiry - day).days / 365)


def step(h: Hedge, day: date, previous: date | None, equity: float, prices: dict, marks: dict, rate: float) -> float:
    """Trade or carry one hedge for one day. Returns the change in the fund's cash, in pounds."""
    flow = 0.0
    if h.open:
        if h.kind == "cds":     # the yearly charge for the cover
            flow -= h.units * h.entry_spread * (day - previous).days / 365 / rate
        if day >= h.expiry or (h.exit_decided and day > h.exit_decided):
            worth = value(h, day, prices, marks)
            flow += (worth - (cost(h, day, worth) if day < h.expiry else 0)) / rate
            h.exit_date = day
    elif h.entry_date is None and day > h.decided and not (h.exit_decided and h.exit_decided <= h.decided):
        if h.kind == "put" and day not in prices[h.underlying].close:
            return 0.0
        dollars = equity * h.size_pct / 100 * rate
        h.entry_date = day
        if h.kind == "put":
            spot = prices[h.underlying].on(day)
            h.units, h.strike = dollars / spot, round(spot * h.strike_pct)
            worth = value(h, day, prices, marks)
            h.entry_value = worth / rate
            flow -= (worth + cost(h, day, worth)) / rate
        else:
            h.units, h.entry_spread = dollars, latest(marks[h.underlying], day)[1]
            flow -= cost(h, day, 0) / rate
    h.flows += flow
    return flow


def resize(h: Hedge, day: date, equity: float, prices: dict, marks: dict, rate: float, band: float) -> float:
    """Return the cover to its share of the fund. Returns the change in cash, in pounds."""
    unit = prices[h.underlying].on(day) if h.kind == "put" else 1.0
    target = equity * h.size_pct / 100 * rate / unit
    change = target - h.units
    if abs(change) <= band * target:
        return 0.0
    part = abs(change) / h.units
    worth, charge = value(h, day, prices, marks) * part, cost(h, day, value(h, day, prices, marks)) * part
    if change < 0:
        flow = worth - charge
    elif h.kind == "put":
        flow = -worth - charge
        h.entry_value += worth / rate
    else:
        spread = latest(marks[h.underlying], day)[1] - ROLL * (day - h.entry_date).days / 365
        h.entry_spread = (h.entry_spread * h.units + spread * change) / target
        flow = -charge
    h.units = target
    h.flows += flow / rate
    return flow / rate


def alerts(hedges: list[Hedge], marks: dict, day: date) -> list[str]:
    out = []
    for h in (h for h in hedges if h.open):
        series = h.volatility or h.underlying
        seen = latest(marks[series], day)[0]
        if (day - seen).days > STALE_DAYS:
            out.append(f"{h.id}: priced from a {series} mark dated {seen}. Add a newer one to marks.csv")
        if h.kind == "put" and (h.expiry - day).days <= 90:
            out.append(f"{h.id}: {(h.expiry - day).days} days left. Sell it and buy the next one")
        if h.kind == "cds" and (day - h.entry_date).days >= 182:
            out.append(f"{h.id}: held six months. Close it and buy the newest series")
    return out
