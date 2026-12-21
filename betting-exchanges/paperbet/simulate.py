"""Run the paper simulation.

    python -m paperbet.simulate --bankroll 100 --days 56 --runs 100

Everything is pretend money on simulated prices. See README.md for what the
assumptions are and why the results are an optimistic upper bound.
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import statistics
from dataclasses import asdict, dataclass, field
from pathlib import Path

from . import quant
from .accounts import BookmakerAccounts, RestrictionConfig
from .feeds.simulated import SimMarketConfig, SimulatedFeed
from .ledger import Ledger
from .strategies import (BookieArb, CrossExchangeArb, ExecConfig, Executor,
                         MatchedBetting, MatchedBettingConfig)

ALL_STRATEGIES = ("matched_betting", "bookie_arb", "cross_exchange_arb")


@dataclass
class SimConfig:
    bankroll: float = 100.0
    days: int = 56
    strategies: tuple[str, ...] = ALL_STRATEGIES
    market: SimMarketConfig = field(default_factory=SimMarketConfig)
    execution: ExecConfig = field(default_factory=ExecConfig)
    restriction: RestrictionConfig = field(default_factory=RestrictionConfig)
    matched: MatchedBettingConfig = field(default_factory=MatchedBettingConfig)


@dataclass
class RunResult:
    seed: int
    start: float
    end: float
    pnl_by_strategy: dict[str, float]
    expected_by_strategy: dict[str, float]
    commission_paid: float
    trades_by_strategy: dict[str, int]
    stats: dict[str, dict]
    accounts_restricted: int
    accounts_total: int
    max_drawdown: float
    equity_curve: list[tuple[int, float]]
    ledger: Ledger | None = None

    @property
    def pnl(self) -> float:
        return self.end - self.start


def run_once(cfg: SimConfig, seed: int, keep_ledger: bool = False,
             feed=None) -> RunResult:
    """One run. With no feed, prices are simulated; pass a HistoricalFeed to
    replay real odds (then the number of days comes from the data)."""
    if feed is None:
        feed = SimulatedFeed(cfg.market, seed=seed)
    days = getattr(feed, "num_days", cfg.days)
    rng = random.Random(seed * 7919 + 1)
    ledger = Ledger(cfg.bankroll, feed.venues)
    accounts = BookmakerAccounts.from_limits(feed.bookie_max_stake, cfg.restriction, rng)
    ex = Executor(ledger, feed.venues, cfg.execution, rng)
    strategies = []
    if "matched_betting" in cfg.strategies:
        strategies.append(MatchedBetting(cfg.matched, accounts, ex, rng))
    if "bookie_arb" in cfg.strategies:
        strategies.append(BookieArb(accounts, ex, rng))
    if "cross_exchange_arb" in cfg.strategies:
        strategies.append(CrossExchangeArb(ex, rng))

    for day in range(days):
        events = feed.events_for_day(day)
        for s in strategies:
            s.run_day(day, events)
        for ev in events:
            if ev.actual_winner is not None:
                ev.winner = ev.actual_winner
            else:
                ev.winner = rng.choices(range(len(ev.selections)), weights=ev.true_probs)[0]
        ledger.settle(events)
        ledger.record_equity(day)

    pnl, exp, n = {}, {}, {}
    for s in strategies:
        ts = [t for t in ledger.trades if t.strategy == s.name]
        pnl[s.name] = round(sum(t.pnl for t in ts), 2)
        exp[s.name] = round(sum(t.expected_profit for t in ts), 2)
        n[s.name] = len(ts)
    peak, mdd = cfg.bankroll, 0.0
    for _, eq in ledger.equity_curve:
        peak = max(peak, eq)
        mdd = max(mdd, peak - eq)
    return RunResult(
        seed=seed, start=cfg.bankroll, end=round(ledger.equity, 2),
        pnl_by_strategy=pnl, expected_by_strategy=exp,
        commission_paid=round(sum(t.commission for t in ledger.trades), 2),
        trades_by_strategy=n, stats={s.name: asdict(s.stats) for s in strategies},
        accounts_restricted=accounts.restricted_count,
        accounts_total=len(accounts.accounts), max_drawdown=round(mdd, 2),
        equity_curve=ledger.equity_curve, ledger=ledger if keep_ledger else None,
    )


def _pct(xs: list[float], q: float) -> float:
    xs = sorted(xs)
    if not xs:
        return 0.0
    k = (len(xs) - 1) * q
    lo, hi = int(k), min(int(k) + 1, len(xs) - 1)
    return xs[lo] + (xs[hi] - xs[lo]) * (k - lo)


def summarise(results: list[RunResult], cfg: SimConfig) -> dict:
    pnls = [r.pnl for r in results]
    out = {
        "bankroll": cfg.bankroll,
        "days": cfg.days,
        "runs": len(results),
        "data_mode": cfg.execution.data_mode,
        "strategies": list(cfg.strategies),
        "total_pnl": {"median": round(statistics.median(pnls), 2),
                      "p5": round(_pct(pnls, 0.05), 2),
                      "p95": round(_pct(pnls, 0.95), 2),
                      "share_losing": round(sum(p < 0 for p in pnls) / len(pnls), 3),
                      # Loss not exceeded in 95% of runs, and the average of the worst 5%.
                      "var95": round(quant.var_es(pnls)[0], 2),
                      "es95": round(quant.var_es(pnls)[1], 2)},
        "by_strategy": {},
        "median_commission_paid": round(statistics.median(r.commission_paid for r in results), 2),
        "median_max_drawdown": round(statistics.median(r.max_drawdown for r in results), 2),
        "median_accounts_restricted": statistics.median(r.accounts_restricted for r in results),
        "accounts_total": results[0].accounts_total,
    }
    for name in cfg.strategies:
        vals = [r.pnl_by_strategy.get(name, 0.0) for r in results]
        trades = [r.trades_by_strategy.get(name, 0) for r in results]
        stats = {k: statistics.median(r.stats[name][k] for r in results)
                 for k in results[0].stats.get(name, {})}
        out["by_strategy"][name] = {
            "median_pnl": round(statistics.median(vals), 2),
            "p5": round(_pct(vals, 0.05), 2),
            "p95": round(_pct(vals, 0.95), 2),
            "median_trades": statistics.median(trades),
            "share_losing": round(sum(v < 0 for v in vals) / len(vals), 3),
            "es95": round(quant.var_es(vals)[1], 2),
            "median_stats": stats,
        }
    return out


def format_report(summary: dict) -> str:
    s = summary
    weeks = s["days"] / 7
    t = s["total_pnl"]
    lines = [
        f"Paper simulation: £{s['bankroll']:.0f} bankroll, {s['days']} days "
        f"({weeks:.0f} weeks), {s['runs']} runs, {s['data_mode']} data",
        "",
        f"Total profit, median: £{t['median']:.2f}  (5th-95th percentile: "
        f"£{t['p5']:.2f} to £{t['p95']:.2f}); runs ending down: {t['share_losing']:.0%}",
        f"Median per week: £{t['median'] / weeks:.2f}",
        ("" if "var95" not in t else
         f"Value at risk (95%): £{t['var95']:.2f}; average loss in the worst 5% of runs: £{t['es95']:.2f}"
         if t["var95"] > 0 else
         f"Even the worst 5% of runs made money: £{-t['es95']:.2f} on average"),
        f"Median exchange commission paid: £{s['median_commission_paid']:.2f}",
        f"Median worst drawdown: £{s['median_max_drawdown']:.2f}",
        f"Bookmaker accounts restricted (median): {s['median_accounts_restricted']:.0f} "
        f"of {s['accounts_total']}",
        "",
        f"{'Strategy':<22}{'Median £':>10}{'5th pct':>10}{'95th pct':>10}{'Trades':>8}"
        f"{'Runs down':>11}",
    ]
    for name, v in s["by_strategy"].items():
        lines.append(f"{name:<22}{v['median_pnl']:>10.2f}{v['p5']:>10.2f}"
                     f"{v['p95']:>10.2f}{v['median_trades']:>8.0f}"
                     f"{v.get('share_losing', 0):>11.0%}")
    lines.append("")
    for name, v in s["by_strategy"].items():
        st = v["median_stats"]
        lines.append(f"{name}: seen {st.get('seen', 0):.0f}, gone before we acted "
                     f"{st.get('stale', 0):.0f}, placed {st.get('placed', 0):.0f}, "
                     f"second leg slipped {st.get('slipped', 0):.0f}, "
                     f"voided by bookmaker {st.get('palped', 0):.0f}, "
                     f"skipped for cash {st.get('no_funds', 0):.0f}")
    return "\n".join(lines)


def write_outputs(out_dir: Path, summary: dict, example: RunResult) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=2))
    (out_dir / "report.txt").write_text(format_report(summary) + "\n")
    with open(out_dir / f"equity_curve_seed{example.seed}.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["day", "equity"])
        w.writerows(example.equity_curve)
    if example.ledger is not None:
        with open(out_dir / f"bets_seed{example.seed}.csv", "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["trade_id", "strategy", "day", "event", "note", "venue", "side",
                        "selection", "stake", "odds", "free_bet", "void", "gross_pnl",
                        "commission"])
            for t in example.ledger.trades:
                for b in t.bets:
                    w.writerow([t.trade_id, t.strategy, t.day, t.event_id, t.note, b.venue,
                                b.side, b.selection, b.stake, b.odds, b.free_bet, b.void,
                                round(b.gross_pnl, 2), round(b.commission, 2)])


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(description="Paper-only betting exchange simulator")
    p.add_argument("--bankroll", type=float, default=100.0)
    p.add_argument("--days", type=int, default=56)
    p.add_argument("--runs", type=int, default=100)
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--data-mode", choices=["delayed", "live"], default="delayed")
    p.add_argument("--strategies", default=",".join(ALL_STRATEGIES),
                   help="comma-separated: " + ", ".join(ALL_STRATEGIES))
    p.add_argument("--out", type=Path, default=None, help="folder for CSV/JSON outputs")
    p.add_argument("--historical", type=Path, nargs="*", default=None,
                   help="football-data.co.uk CSV files to replay instead of simulated prices")
    p.add_argument("--closing", action="store_true", help="historical: use closing prices")
    p.add_argument("--exchange-commission", type=float, default=0.05,
                   help="historical: commission at the exchange (0.05 Betfair, 0.02 others)")
    p.add_argument("--lay-ticks", type=int, default=1,
                   help="historical: assumed lay price, in ticks above the published back")
    a = p.parse_args(argv)

    strategies = tuple(s.strip() for s in a.strategies.split(",") if s.strip())
    bad = set(strategies) - set(ALL_STRATEGIES)
    if bad:
        p.error(f"unknown strategies: {', '.join(sorted(bad))}")
    cfg = SimConfig(bankroll=a.bankroll, days=a.days, strategies=strategies,
                    execution=ExecConfig(data_mode=a.data_mode))
    feed = None
    if a.historical:
        from .feeds.footballdata import HistoricalFeed
        if "cross_exchange_arb" in strategies:
            strategies = tuple(s for s in strategies if s != "cross_exchange_arb")
            cfg.strategies = strategies
            print("Note: historical data has one exchange, so cross-exchange arbs are skipped.")
        hist = HistoricalFeed(a.historical, closing=a.closing,
                              exchange_commission=a.exchange_commission,
                              lay_ticks=a.lay_ticks)
        cfg.days = hist.num_days
        print(f"Replaying {hist.num_matches} real matches, {hist.start} to {hist.end}")
        feed = hist
    results = [run_once(cfg, a.seed + i, keep_ledger=(i == 0), feed=feed)
               for i in range(a.runs)]
    summary = summarise(results, cfg)
    print(format_report(summary))
    if a.out:
        write_outputs(a.out, summary, results[0])
        print(f"\nWrote {a.out}/summary.json, report.txt and seed {a.seed} bet log")


if __name__ == "__main__":
    main()
