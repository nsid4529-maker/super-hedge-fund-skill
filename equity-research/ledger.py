"""Paper ledger for the long/short share fund. Pretend money only.

  python3 ledger.py            # fetch prices, replay every trade, rewrite state/
  python3 ledger.py --cache D  # reuse prices already saved in D

Trades live in portfolio.csv, and crash cover (a put and a CDS index) in hedges.csv, priced by hedges.py. A trade decided on one day is filled at the first US close after it,
so no pick is ever filled at a price that was already known. The whole history is replayed on every
run, which keeps splits and dividends right; an earlier day whose equity moves is reported.
Money paid in and rebalancing days are listed in plan.csv, and happen at the first US close on or after the date. Rebalancing
returns every holding to its weight, skipping any within REBALANCE_BAND of it.
Weights are a share of the fund's equity on the fill date. All values are in pounds.
"""
from __future__ import annotations

import argparse
import csv
import json
import time
import urllib.error
import urllib.request
from bisect import bisect_right
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import hedges as H

HERE = Path(__file__).parent
START_CAPITAL = 100.0       # used only when no plan is given
REBALANCE_BAND = 0.05       # leave a holding alone if it is within 5% of its target size
FX = "GBPUSD=X"
WORLD = "ACWI"              # world shares tracker, US-listed, turned into pounds
INDEXES = {"sp500": "SPY", "nasdaq100": "QQQ", "ftse100": "ISF.L"}     # trackers, given the same money on the same days
CASH_RATE = 0.04            # the comparison cash account; the fund's own cash earns nothing
TRACKER_SHARE = 0.5         # the "mix" benchmark: half tracker, half cash, close to the fund's market risk

# Trading 212 terms where published; spreads are assumptions. Sources: notes/2026-12-22/evidence_and_costs.md
LONG_TRADE_COST = 0.00175   # each way: 0.15% currency fee + 0.025% half spread
SHORT_TRADE_COST = 0.001    # each way: half of a 0.2% spread
SHORT_FX_ON_PNL = 0.005     # currency fee on a short's profit or loss, when closed
SHORT_FINANCING = 0.105     # a year. The higher of two published Trading 212 figures
SHORT_FINANCING_LOW = 0.016 # the lower one
DIVIDEND_TAX = 0.15         # US withholding on dividends from longs

LIMITS = {"long": 80.0, "short": 35.0, "one_long": 10.0, "one_short": 6.0}


@dataclass
class Series:
    """Closing prices and dividends per share, by date."""
    close: dict[date, float]
    dividends: dict[date, float] = field(default_factory=dict)

    def __post_init__(self):
        self._days = sorted(self.close)

    def on(self, day: date) -> float:
        """The latest close on or before this day."""
        i = bisect_right(self._days, day)
        if not i:
            raise ValueError(f"no price on or before {day}")
        return self.close[self._days[i - 1]]


@dataclass
class Event:
    """A line of plan.csv."""
    day: date
    paid_in: float
    rebalance: bool


@dataclass
class Trade:
    ticker: str
    name: str
    side: str
    weight_pct: float
    decided: date
    exit_decided: date | None = None
    units: float = 0.0
    entry_date: date | None = None
    entry_price: float = 0.0
    entry_value: float = 0.0
    income: float = 0.0     # dividends received less paid, financing and costs, in pounds
    exit_date: date | None = None
    realised: float = 0.0

    @property
    def open(self) -> bool:
        return self.entry_date is not None and self.exit_date is None

    def value(self, price: float, fx: float) -> float:
        return self.units * price / fx

    def gain(self, price: float, fx: float) -> float:
        """Price profit in pounds. A CFD's profit is made in dollars; a share also carries the currency."""
        if self.side == "long":
            return self.value(price, fx) - self.entry_value
        return self.units * (self.entry_price - price) / fx


def read_trades(path: Path) -> list[Trade]:
    with path.open() as f:
        rows = list(csv.DictReader(f))
    trades = [Trade(r["ticker"], r["name"], r["side"], float(r["weight_pct"]), date.fromisoformat(r["decided"]),
                    date.fromisoformat(r["exit_decided"]) if r["exit_decided"] else None) for r in rows]
    check(trades)
    return trades


def read_plan(path: Path) -> list[Event]:
    with path.open() as f:
        plan = [Event(date.fromisoformat(r["date"]), float(r["paid_in"]), r["rebalance"] == "yes") for r in csv.DictReader(f)]
    if not plan or plan[0].paid_in <= 0 or plan != sorted(plan, key=lambda e: e.day):
        raise ValueError("plan.csv must be in date order and start with money paid in")
    return plan


def resize(t: Trade, target: float, price: float, rate: float, band: float = REBALANCE_BAND) -> float:
    """Bring an open trade to `target` pounds. Returns the change in the fund's cash."""
    now = t.value(price, rate)
    change = target - now
    if abs(change) <= band * target:
        return 0.0
    if change < 0:
        part = -change / now
        gain = t.gain(price, rate) * part
        t.realised += gain
        cost = -change * (LONG_TRADE_COST if t.side == "long" else SHORT_TRADE_COST)
        if t.side == "short":
            cost += abs(gain) * SHORT_FX_ON_PNL
        t.units *= 1 - part
        t.entry_value *= 1 - part
        flow = (-change if t.side == "long" else gain) - cost
    else:
        extra = change * rate / price
        cost = change * (LONG_TRADE_COST if t.side == "long" else SHORT_TRADE_COST)
        t.entry_price = (t.entry_price * t.units + price * extra) / (t.units + extra)
        t.units += extra
        t.entry_value += change
        flow = (-change if t.side == "long" else 0.0) - cost
    t.income -= cost
    return flow


def check(trades: list[Trade]) -> None:
    """Stop if the book as decided breaks the fund's size limits."""
    held = [t for t in trades if t.exit_decided is None]
    for t in trades:
        if t.side not in ("long", "short"):
            raise ValueError(f"{t.ticker}: side must be long or short")
    if len({t.ticker for t in held}) != len(held):
        raise ValueError("a company appears twice among open positions")
    if sum(t.weight_pct for t in held if t.side == "long") > 99:
        raise ValueError("leave at least 1% in cash for costs and crash cover")
    for side in ("long", "short"):
        sizes = [t.weight_pct for t in held if t.side == side and t.ticker != WORLD]     # the tracker is not a pick
        if sum(sizes) > LIMITS[side] or max(sizes, default=0) > LIMITS[f"one_{side}"]:
            raise ValueError(f"{side} positions break the size limits")


@dataclass
class Tracker:
    """A tracker bought with the fund's payments. Dividends are kept as cash."""
    prices: Series
    in_pounds: bool = False
    units: float = 0.0
    income: float = 0.0

    def add(self, pounds: float, day: date, rate: float) -> None:
        self.units += pounds * (1 if self.in_pounds else rate) / self.prices.on(day)

    def value(self, day: date, rate: float) -> float:
        return self.units * self.prices.on(day) / (1 if self.in_pounds else rate) + self.income

    def collect(self, previous: date, day: date, rate: float) -> None:
        paid = sum(d for when, d in self.prices.dividends.items() if previous < when <= day)
        self.income += self.units * paid * (1 if self.in_pounds else (1 - DIVIDEND_TAX) / rate)


def replay(trades: list[Trade], prices: dict[str, Series], fx: Series, days: list[date],
           hedges: list[H.Hedge] = (), marks: dict | None = None, plan: list[Event] | None = None) -> list[dict]:
    """Walk the market days in order, filling trades and marking the fund to each close."""
    first, *later = plan or [Event(days[0] if days else date.min, START_CAPITAL, False)]
    cash, financing, rows, previous = first.paid_in, 0.0, [], None
    paid_in, index, last_equity = first.paid_in, 100.0, first.paid_in
    trackers = {k: Tracker(prices[t], t.endswith(".L")) for k, t in {"world": WORLD, **INDEXES}.items() if t in prices}
    start_day, deposit = None, first.paid_in

    def equity(day: date) -> float:
        rate = fx.on(day)
        held = [t for t in trades if t.open]
        return cash + sum(t.value(prices[t.ticker].on(day), rate) if t.side == "long"
                          else t.gain(prices[t.ticker].on(day), rate) for t in held) + hedge_value(day)

    def hedge_value(day: date) -> float:
        return sum(H.value(h, day, prices, marks) for h in hedges if h.open) / fx.on(day)

    def top_up(day: date) -> float:
        """Cash raised by selling tracker when the fund's cash has run out, as it can after buying cover."""
        held = [t for t in trades if t.open and t.ticker == WORLD and t.side == "long"]
        if cash >= 0 or not held:
            return 0.0
        price, rate = prices[WORLD].on(day), fx.on(day)
        return resize(held[0], held[0].value(price, rate) + cash / (1 - LONG_TRADE_COST), price, rate, band=0)

    for day in days:
        rate = fx.on(day)
        for t in (t for t in trades if t.open):
            price = prices[t.ticker].on(day)
            paid = t.units * prices[t.ticker].dividends.get(day, 0.0) / rate
            flow = paid * (1 - DIVIDEND_TAX) if t.side == "long" else -paid
            if t.side == "short":
                charge = t.value(price, rate) * SHORT_FINANCING * (day - previous).days / 365
                financing += charge
                flow -= charge
            t.income += flow
            cash += flow

        for t in trades:
            if t.open and t.exit_decided and day > t.exit_decided:
                price = prices[t.ticker].on(day)
                value, gain = t.value(price, rate), t.gain(price, rate)
                if t.side == "long":
                    cost = value * LONG_TRADE_COST
                    cash += value - cost
                else:
                    cost = value * SHORT_TRADE_COST + abs(gain) * SHORT_FX_ON_PNL
                    cash += gain - cost
                t.income -= cost
                t.realised, t.exit_date = t.realised + gain, day

        due = [e for e in later if e.day <= day]
        later = later[len(due):]
        added = sum(e.paid_in for e in due)
        cash += added
        paid_in += added
        if any(e.rebalance for e in due):
            base = equity(day)
            cash += sum(H.resize(h, day, base, prices, marks, rate, REBALANCE_BAND) for h in hedges if h.open and h.entry_date != day)
            base, changes = equity(day) - hedge_value(day), []      # cover that has gained cannot be spent on shares
            for t in (t for t in trades if t.open):
                if day in prices[t.ticker].close:
                    changes.append(resize(t, base * t.weight_pct / 100, prices[t.ticker].close[day], rate))
            cash += sum(changes)
            cash += top_up(day)
            if cash < -1e-9:
                raise ValueError(f"{day}: not enough cash to rebalance")

        fills = [t for t in trades if t.entry_date is None and day > t.decided
                 and not (t.exit_decided and t.exit_decided <= t.decided)]
        if fills:
            base = equity(day)
            for t in fills:
                if day not in prices[t.ticker].close:
                    continue        # no trading in this share today; try the next close
                price, amount = prices[t.ticker].close[day], base * t.weight_pct / 100
                cost = amount * (LONG_TRADE_COST if t.side == "long" else SHORT_TRADE_COST)
                t.units, t.entry_date, t.entry_price, t.entry_value = amount * rate / price, day, price, amount
                t.income -= cost
                cash -= cost + (amount if t.side == "long" else 0)
        size = equity(day) if hedges else 0.0
        for h in hedges:
            cash += H.step(h, day, previous, size, prices, marks, rate)
        if fills or hedges:
            cash += top_up(day)
            if cash < -1e-9:
                raise ValueError(f"{day}: not enough cash for these trades")

        if start_day is None:
            if not any(t.open for t in trades):
                previous = day
                deposit += added
                last_equity += added
                continue
            start_day = day
            deposit += added
            for t in trackers.values():
                t.add(deposit, day, rate)
        else:
            deposit = deposit * (1 + CASH_RATE) ** ((day - previous).days / 365) + added
            for t in trackers.values():
                t.collect(previous, day, rate)
                t.add(added, day, rate)
        tracker = trackers["world"].value(day, rate)

        def side_total(side: str) -> float:
            return sum(t.value(prices[t.ticker].on(day), rate) for t in trades if t.open and t.side == side)

        def side_profit(side: str) -> float:
            return sum(t.income + t.realised + (t.gain(prices[t.ticker].on(day), rate) if t.open else 0)
                       for t in trades if t.side == side and t.entry_date)

        longs, shorts, now = side_total("long"), side_total("short"), equity(day)
        index *= (now - added) / last_equity
        last_equity = now
        rows.append({
            "date": day.isoformat(), "equity": now, "paid_in": paid_in, "index": index, "open_exposure": longs + shorts, "long_value": longs, "short_value": shorts,
            "profit_longs": side_profit("long"), "profit_shorts": side_profit("short"),
            "profit_hedges": sum(h.flows for h in hedges) + hedge_value(day), "short_financing_paid": financing,
            "equity_at_low_financing": now + financing * (1 - SHORT_FINANCING_LOW / SHORT_FINANCING),
            "gbpusd": rate, "world_tracker": tracker, "tracker_cash_mix": TRACKER_SHARE * tracker + (1 - TRACKER_SHARE) * deposit, "cash": deposit,
            **{k: t.value(day, rate) for k, t in trackers.items() if k != "world"},
        })
        previous = day
    return rows


def warnings(trades: list[Trade], prices: dict[str, Series], rows: list[dict]) -> list[str]:
    """Positions and fund losses that the rules say must be reviewed. Nothing is traded automatically."""
    out = []
    if not rows:
        return out
    day = date.fromisoformat(rows[-1]["date"])
    for t in (t for t in trades if t.open):
        move = prices[t.ticker].on(day) / t.entry_price - 1
        if t.side == "long" and move <= -0.20:
            out.append(f"{t.ticker}: long down {-move:.0%} since entry. Re-check the reasons for holding it")
        if t.side == "short" and move >= 0.30:
            out.append(f"{t.ticker}: short up {move:.0%} against us. Halve or close it")
        elif t.side == "short" and move >= 0.15:
            out.append(f"{t.ticker}: short up {move:.0%} against us. Re-check the reasons for holding it")
        share = t.value(prices[t.ticker].on(day), rows[-1]["gbpusd"]) / rows[-1]["equity"] * 100
        if t.ticker != WORLD and share > LIMITS[f"one_{t.side}"]:
            out.append(f"{t.ticker}: now {share:.1f}% of the fund, over the limit")
    peak = max(100.0, *(r["index"] for r in rows))      # the index ignores money paid in, which would hide a loss
    fall = 1 - rows[-1]["index"] / peak
    if fall >= 0.20:
        out.append(f"Fund is {fall:.0%} below its peak. Close the shorts and move to a tracker or cash")
    elif fall >= 0.12:
        out.append(f"Fund is {fall:.0%} below its peak. Halve every position")
    return out


def fetch(ticker: str, cache: Path | None, now: datetime) -> Series:
    """Daily closes from Yahoo. Today's bar is dropped until the US market has closed."""
    path = cache / f"{ticker}.json" if cache else None
    if path and path.exists():
        data = path.read_bytes()
    else:
        url = f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}?range=2y&interval=1d&events=div"
        for wait in (0, 3, 10, 30):
            time.sleep(wait)
            try:
                request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (paper research)"})
                data = urllib.request.urlopen(request, timeout=30).read()
                break
            except (urllib.error.URLError, TimeoutError) as e:
                error = e
        else:
            raise SystemExit(f"could not fetch {ticker}: {error}")
        if path:
            path.write_bytes(data)
    return parse(json.loads(data), now)


def parse(data: dict, now: datetime) -> Series:
    result = data["chart"]["result"][0]
    offset = result["meta"].get("gmtoffset", 0)

    def local(ts: int) -> date:
        return datetime.fromtimestamp(ts + offset, timezone.utc).date()

    # 21:15 UTC is after the New York close all year round
    last = now.date() if (now.hour, now.minute) >= (21, 15) else now.date() - timedelta(days=1)
    closes = result["indicators"]["quote"][0]["close"]
    close = {local(ts): c for ts, c in zip(result["timestamp"], closes) if c and local(ts) <= last}
    paid = result.get("events", {}).get("dividends", {}).values()
    return Series(close, {local(d["date"]): d["amount"] for d in paid if local(d["date"]) <= last})


def changed_history(path: Path, rows: list[dict]) -> list[str]:
    """Days whose recorded equity differs by more than a penny from this replay."""
    if not path.exists():
        return []
    with path.open() as f:
        old = {r["date"]: float(r["equity"]) for r in csv.DictReader(f)}
    new = {r["date"]: r["equity"] for r in rows}
    return [f"{d}: equity was recorded as £{v:.2f}, now {'£%.2f' % new[d] if d in new else 'missing'}"
            for d, v in old.items() if d not in new or abs(new[d] - v) > 0.011]


def save(folder: Path, trades: list[Trade], prices: dict[str, Series], rows: list[dict], alerts: list[str],
         hedges: list[H.Hedge] = (), marks: dict | None = None, start: float = START_CAPITAL) -> None:
    folder.mkdir(exist_ok=True)
    waiting = [{"ticker": t.ticker, "side": t.side, "weight_pct": t.weight_pct} for t in trades if t.entry_date is None]
    waiting += [{"ticker": h.id, "side": h.kind, "weight_pct": h.size_pct} for h in hedges if h.entry_date is None]
    state = {"start_capital": start, "paid_in": start, "as_of": None, "equity": start, "open_exposure": 0.0,
             "positions": [], "hedges": [], "waiting_to_fill": waiting, "alerts": alerts}
    if rows:
        last = rows[-1]
        day, rate = date.fromisoformat(last["date"]), last["gbpusd"]
        state |= {"as_of": last["date"], "equity": round(last["equity"], 2), "paid_in": last["paid_in"], "open_exposure": round(last["open_exposure"], 2)}
        state["positions"] = [{
            "ticker": t.ticker, "name": t.name, "side": t.side, "value": round(t.value(prices[t.ticker].on(day), rate), 2),
            "entry_date": t.entry_date.isoformat(), "entry_price_usd": round(t.entry_price, 2),
            "price_usd": round(prices[t.ticker].on(day), 2),
            "profit": round(t.income + t.realised + t.gain(prices[t.ticker].on(day), rate), 2)} for t in trades if t.open]
        for h in (h for h in hedges if h.open):
            worth = H.value(h, day, prices, marks) / rate
            state["hedges"].append({"id": h.id, "kind": h.kind, "entry_date": h.entry_date.isoformat(), "covers": round(h.units * (
                prices[h.underlying].on(day) if h.kind == "put" else 1) / rate, 2), "value": round(worth, 2),
                "profit": round(h.flows + worth, 2)})
        with (folder / "returns.csv").open("w", newline="") as f:
            out = csv.DictWriter(f, list(last), lineterminator="\n")
            out.writeheader()
            out.writerows({k: v if k == "date" else round(v, 4) for k, v in r.items()} for r in rows)
    (folder / "state.json").write_text(json.dumps(state, indent=1) + "\n")


def main() -> None:
    ap = argparse.ArgumentParser(description="Replay the paper long/short share fund")
    ap.add_argument("--cache", type=Path, help="folder of saved price files to reuse")
    args = ap.parse_args()
    if args.cache:
        args.cache.mkdir(parents=True, exist_ok=True)
    now, trades = datetime.now(timezone.utc), read_trades(HERE / "portfolio.csv")
    hedges, marks = H.read_hedges(HERE / "hedges.csv"), H.read_marks(HERE / "marks.csv")
    wanted = {WORLD, *INDEXES.values(), *(t.ticker for t in trades), *(h.underlying for h in hedges if h.kind == "put")}
    prices = {t: fetch(t, args.cache, now) for t in sorted(wanted)}
    fx = fetch(FX, args.cache, now)
    plan = read_plan(HERE / "plan.csv")
    first = min(t.decided for t in trades)
    rows = replay(trades, prices, fx, sorted(d for d in prices[WORLD].close if d > first), hedges, marks, plan)
    alerts = changed_history(HERE / "state" / "returns.csv", rows) + warnings(trades, prices, rows)
    if rows:
        alerts += H.alerts(hedges, marks, date.fromisoformat(rows[-1]["date"]))
    save(HERE / "state", trades, prices, rows, alerts, hedges, marks, plan[0].paid_in)
    if not rows:
        print(f"No US close since {first}. {len(trades) + len(hedges)} trades will fill at the next one.")
        return
    r = rows[-1]
    print(f"{r['date']}  fund £{r['equity']:.2f} from £{r['paid_in']:.0f} paid in  longs {r['profit_longs']:+.2f}  shorts {r['profit_shorts']:+.2f}  hedges {r['profit_hedges']:+.2f}  "
          f"(low short fee: £{r['equity_at_low_financing']:.2f})")
    print(f"compare  world tracker £{r['world_tracker']:.2f}  tracker/cash mix £{r['tracker_cash_mix']:.2f}  cash £{r['cash']:.2f}  "
          + "  ".join(f"{k} £{r[k]:.2f}" for k in INDEXES))
    for line in alerts:
        print("!", line)


if __name__ == "__main__":
    main()
