"""Paper takeover-arbitrage strategy: buy UK cash-takeover targets below the offer price.

A deal is bought only if the gap still beats cash after costs AND after an
allowance for the deal collapsing. Paper only: nothing here can place an order.

  python3 arb.py scan               rank the deals in deals.csv, change nothing
  python3 arb.py run                settle, buy, write state/ (from START onwards)

deals.csv is kept by hand: re-read each deal's latest announcement before a run.
To close a deal, add it to outcomes.csv: ticker,date,price_p,result
"""
from __future__ import annotations

import argparse
import csv
import json
import urllib.request
from dataclasses import dataclass
from datetime import date, datetime, timezone
from pathlib import Path

HERE = Path(__file__).parent
START = date(2027, 1, 22)      # the day after the matched betting phase ends
CASH_RATE = 0.04               # Bank Rate, held at 4% on 17 Dec 2026
STAMP = 0.005                  # stamp duty on main-market shares; AIM is exempt
PAY_DAYS = 14                  # cash is paid up to 14 days after completion
MAX_AGE_DAYS = 7               # don't trade on deal facts older than this
BANK = 100.0
MAX_WEIGHT = 0.10              # of equity in one deal
MIN_EDGE = 0.005               # expected gain over cash, per pound put in

# Chance that a deal collapses, by what is left to clear.
# new = target's holders haven't voted yet. Measured: 12 of 171 friendly European cash bids
#   failed, 1997-2005 (Rohani & Wanzelius 2010, table 2); 95% range 4% to 12%.
# The other three are ASSUMPTIONS. For scale, 11 of 114 UK offers of every kind lapsed or
#   were withdrawn in 2023-25 (Takeover Panel).
FAIL = {"cleared": 0.01, "routine": 0.04, "new": 0.07, "contested": 0.12}
# A new offer can still be raised. 9% of UK firm offers were, in 2023 and in 2024 (Davis Polk).
# The size of a raise is an ASSUMPTION. Not counted once the bidder calls its offer final.
RAISE_CHANCE = 0.09
RAISE_SIZE = 0.05


@dataclass
class Deal:
    ticker: str
    target: str
    offer_p: float
    all_cash: bool
    recommended: bool
    main_market: bool
    risk: str
    done_by: date
    undisturbed_p: float | None
    checked: date
    final: bool = False


def load_deals(path: Path) -> list[Deal]:
    with open(path, newline="") as f:
        return [Deal(r["ticker"], r["target"], float(r["offer_p"]), r["all_cash"] == "1",
                     r["recommended"] == "1", r["main_market"] == "1", r["risk"],
                     date.fromisoformat(r["done_by"]),
                     float(r["undisturbed_p"]) if r["undisturbed_p"] else None,
                     date.fromisoformat(r["checked"]), r["final"] == "1") for r in csv.DictReader(f)]


def slippage(daily_value: float) -> float:
    """Assumed cost of crossing the bid-offer gap, from average daily value traded (GBP)."""
    return 0.001 if daily_value >= 5e6 else 0.003 if daily_value >= 5e5 else 0.01


def evaluate(d: Deal, price_p: float, daily_value: float, today: date) -> dict:
    """Economics of buying today at price_p. All returns are per pound put in."""
    slip = slippage(daily_value)
    cost = price_p * (1 + slip) * (1 + (STAMP if d.main_market else 0))
    days = (d.done_by - today).days + PAY_DAYS
    out = {"ticker": d.ticker, "target": d.target, "price_p": price_p, "cost_p": cost, "days": days}
    why = []
    if not d.all_cash:
        why.append("not all cash")
    if not d.recommended:
        why.append("not recommended")
    if (today - d.checked).days > MAX_AGE_DAYS:
        why.append("deal facts are stale")
    if days <= PAY_DAYS:
        why.append("past its expected completion date")
    if d.undisturbed_p is None:
        why.append("no pre-bid price")
    if d.undisturbed_p is not None and days > 0:
        gain = d.offer_p / cost - 1
        loss = 1 - d.undisturbed_p * (1 - slip) / cost
        cash = (1 + CASH_RATE) ** (days / 365) - 1
        p = FAIL[d.risk]
        can_rise = d.risk == "new" and not d.final
        raised = RAISE_CHANCE * RAISE_SIZE * d.offer_p / cost if can_rise else 0.0
        edge = (1 - p) * gain + raised - p * loss - cash
        out.update(gain=gain, loss=loss, cash=cash, fail=p, edge=edge,
                   breakeven_fail=(gain - cash) / (gain + loss) if gain + loss > 0 else 0.0)
        if edge < MIN_EDGE:
            why.append("gap too small for the risk")
    out["reject"] = "; ".join(why)
    return out


def yahoo(ticker: str) -> tuple[float, float, date]:
    """Latest price in pence, average daily value traded in GBP, and the price's date."""
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}.L?range=1mo&interval=1d"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (paper research)"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        r = json.load(resp)["chart"]["result"][0]
    if r["meta"]["currency"] != "GBp":
        raise ValueError(f"{ticker}: expected pence, got {r['meta']['currency']}")
    q = r["indicators"]["quote"][0]
    traded = [c * v / 100 for c, v in zip(q["close"], q["volume"]) if c and v is not None]
    when = datetime.fromtimestamp(r["meta"]["regularMarketTime"], timezone.utc).date()
    return r["meta"]["regularMarketPrice"], sum(traded) / max(len(traded), 1), when


def new_state() -> dict:
    return {"cash": BANK, "last": None, "open": {}, "closed": [], "skipped": {}, "skipped_done": []}


def accrue(state: dict, today: date) -> None:
    if state["last"]:
        days = (today - date.fromisoformat(state["last"])).days
        if days < 0:
            raise ValueError("run date is before the last run")
        state["cash"] *= (1 + CASH_RATE) ** (days / 365)
    state["last"] = today.isoformat()


def settle(state: dict, outcomes: list[dict], today: date) -> None:
    """Close positions with a recorded outcome: the cash paid, or the sale price after a collapse."""
    for o in outcomes:
        pos = state["open"].get(o["ticker"])
        when = date.fromisoformat(o["date"])
        if not pos or when > today or when < date.fromisoformat(pos["bought"]):
            continue
        proceeds = pos["shares"] * float(o["price_p"]) / 100
        # cash that arrived before this run has been earning interest since
        state["cash"] += proceeds * (1 + CASH_RATE) ** ((today - when).days / 365)
        state["closed"].append({**pos, "ticker": o["ticker"], "sold": o["date"], "result": o["result"],
                                "proceeds": proceeds, "pnl": proceeds - pos["cost"]})
        del state["open"][o["ticker"]]


def track_skipped(state: dict, ranked: list[dict], outcomes: list[dict], today: date) -> None:
    """Record what each rejected deal would have cost, and what it paid in the end.

    This shows whether the rule is too strict. A deal bought later stops being tracked.
    """
    for e in ranked:
        if "edge" in e and e["reject"] and e["ticker"] not in state["open"]:
            state["skipped"].setdefault(e["ticker"], {"seen": today.isoformat(), "cost_p": e["cost_p"],
                                                      "edge": e["edge"], "why": e["reject"]})
    for t in state["open"]:
        state["skipped"].pop(t, None)
    for o in outcomes:
        s = state["skipped"].get(o["ticker"])
        when = date.fromisoformat(o["date"])
        if not s or when > today or when < date.fromisoformat(s["seen"]):
            continue
        ret = float(o["price_p"]) / s["cost_p"] - 1
        cash = (1 + CASH_RATE) ** ((when - date.fromisoformat(s["seen"])).days / 365) - 1
        state["skipped_done"].append({**s, "ticker": o["ticker"], "ended": o["date"], "result": o["result"],
                                      "return": ret, "over_cash": ret - cash})
        del state["skipped"][o["ticker"]]


def equity(state: dict, prices: dict[str, float]) -> float:
    return state["cash"] + sum(p["shares"] * prices.get(t, p["mark_p"]) / 100
                               for t, p in state["open"].items())


def buy(state: dict, ranked: list[dict], prices: dict[str, float], today: date) -> list[str]:
    bought = []
    held_before = {c["ticker"] for c in state["closed"]} | set(state["open"])
    size = equity(state, prices) * MAX_WEIGHT
    for e in ranked:
        if e["reject"] or e["ticker"] in held_before or state["cash"] < size:
            continue
        state["cash"] -= size
        state["open"][e["ticker"]] = {"bought": today.isoformat(), "cost": size,
                                      "shares": size / e["cost_p"] * 100, "mark_p": e["price_p"]}
        bought.append(e["ticker"])
    return bought


def table(rows: list[dict]) -> str:
    out = ["| Target | Price | Gain if it completes | Loss if it collapses | Break-even collapse chance "
           "| Assumed chance | Expected edge over cash | Verdict |", "|---|---|---|---|---|---|---|---|"]
    for e in rows:
        if "edge" in e:
            out.append(f"| {e['target']} | {e['price_p']:g}p | {e['gain']:.1%} | -{e['loss']:.0%} | "
                       f"{max(e['breakeven_fail'], 0):.1%} | {e['fail']:.0%} | {e['edge']:+.1%} | "
                       f"{e['reject'] or 'BUY'} |")
        else:
            out.append(f"| {e['target']} | {e['price_p']:g}p | | | | | | {e['reject']} |")
    return "\n".join(out)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["scan", "run"])
    ap.add_argument("--date", type=date.fromisoformat, default=date.today())
    ap.add_argument("--deals", type=Path, default=HERE / "deals.csv")
    ap.add_argument("--state", type=Path, default=HERE / "state")
    a = ap.parse_args()
    if a.cmd == "run" and a.date < START:
        raise SystemExit(f"The paper run starts on {START}. Use scan until then.")

    rows, prices = [], {}
    for d in load_deals(a.deals):
        try:
            price, value, when = yahoo(d.ticker)
        except Exception as ex:  # one missing quote must not stop the others
            print(f"{d.ticker}: no price ({ex})")
            continue
        prices[d.ticker] = price
        e = evaluate(d, price, value, a.date)
        if (a.date - when).days > 5:
            e["reject"] = "; ".join(filter(None, [e["reject"], f"last price is from {when}"]))
        rows.append(e)
    rows.sort(key=lambda e: e.get("edge", -9), reverse=True)
    print(table(rows))
    if a.cmd == "scan":
        return

    path = a.state / "state.json"
    state = json.loads(path.read_text()) if path.exists() else new_state()
    accrue(state, a.date)
    outcomes = a.state / "outcomes.csv"
    ended = []
    if outcomes.exists():
        with open(outcomes, newline="") as f:
            ended = list(csv.DictReader(f))
    settle(state, ended, a.date)
    for t, p in state["open"].items():
        p["mark_p"] = prices.get(t, p["mark_p"])
    bought = buy(state, rows, prices, a.date)
    done = {o["ticker"] for o in ended}
    track_skipped(state, [e for e in rows if e["ticker"] not in done], ended, a.date)
    a.state.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(state, indent=1))
    eq = equity(state, prices)
    benchmark = BANK * (1 + CASH_RATE) ** ((a.date - START).days / 365)
    new = not (a.state / "returns.csv").exists()
    with open(a.state / "returns.csv", "a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["date", "equity", "cash_only_benchmark", "open", "closed", "bought"])
        w.writerow([a.date, f"{eq:.2f}", f"{benchmark:.2f}", len(state["open"]),
                    len(state["closed"]), " ".join(bought)])
    print(f"\nEquity £{eq:.2f} against £{benchmark:.2f} in cash. Bought: {', '.join(bought) or 'nothing'}")
    if state["skipped_done"]:
        over = [s["over_cash"] for s in state["skipped_done"]]
        print(f"Skipped deals that have ended: {len(over)}, average {sum(over) / len(over):+.1%} against cash")


if __name__ == "__main__":
    main()
