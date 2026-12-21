# paperbet: paper-only betting exchange simulator

A simulator for the UK betting exchange strategies in [RESEARCH.md](RESEARCH.md).
**Pretend money only.** There is no code that logs in to, or places bets with,
any bookmaker or exchange.

## Account safety

A known Betfair scam: someone offers to "trade your account for you" for a
share of the profits, gets your login, then backs big outsiders from your
account while laying the same bets on their own. When the outsider loses,
your money has moved to them. If it wins, they ask you to deposit more.

- Never share your Betfair (or any bookmaker) password, and never let anyone
  trade your account for you. Nobody legitimate needs your login.
- Keep 2-step verification on.
- This simulator and the paper agent never need your credentials. They read
  public prices and cannot place bets.
- If it happens to you, contact Betfair security straight away (they can
  trace the other side of the bets), and report it to Action Fraud.

## Run it

```bash
cd betting-exchanges
python3 -m paperbet.simulate --bankroll 100 --days 56 --runs 100 --out results/my_run
python3 -m pytest            # 24 tests, no network needed
```

Options: `--strategies matched_betting,bookie_arb,cross_exchange_arb`,
`--data-mode delayed|live` (how fresh our prices are), `--seed`, `--days`.
With `--out` it writes `summary.json`, `report.txt`, a daily equity curve and a
bet-by-bet log for the first run. Plain Python 3.11+, no dependencies.

## What it does

Each simulated day:

1. A feed produces about 200 markets with prices from 4 exchanges (Betfair 5%
   commission; Smarkets, Betdaq, Matchbook 2%) and 12 bookmakers.
2. Strategies look for work, in this order:
   - **Matched betting**: one sign-up offer per bookmaker (bet £10, get a
     £10-£30 free bet), then occasional £5 reload offers while the account is
     unrestricted. Qualifying bets and free bets are hedged on the exchange
     with the best price after commission.
   - **Bookmaker vs exchange arbs**: back at a bookmaker, lay on an exchange,
     only if the locked-in margin is at least 0.5% and worth at least 20p. At
     most 10 a day (one person placing bets by hand).
   - **Cross-exchange arbs**: back on one exchange, lay on another.
3. An execution model decides what actually happens: the opportunity may
   already be gone (60% of the time with the free, delayed Betfair key; 25% with
   a live key), the second leg may fill 1-2 ticks worse (30%), and a bookmaker
   may void a winning-looking arb bet as a "palpable error" (2%), leaving the
   exchange lay unhedged.
4. Each arb or offer has a chance of getting that bookmaker account
   restricted, after which its max stake drops to £2 and offers stop.
5. Results are drawn from the true probabilities, bets settle, and exchange
   commission is charged on net winnings per market.

Code map: `odds.py` (maths, Betfair tick ladder), `feeds/simulated.py`
(prices), `strategies.py` (strategies and fill model), `accounts.py`
(restriction model), `ledger.py` (pretend cash and settlement),
`simulate.py` (runner and report).

## How far to trust it

The prices are **synthetic**. Spreads, bookmaker margins and noise, liquidity,
offer frequency and restriction rates are assumptions written as defaults in
`SimMarketConfig`, `ExecConfig`, `MatchedBettingConfig` and
`RestrictionConfig`. Change them and the answer changes. The structure (maths,
commission, capital limits, fill and restriction mechanics) is what this
version gets right; the numbers become meaningful only once a live feed
replaces the simulated one.

Not modelled yet: deposit and withdrawal delays between accounts, offer terms
beyond minimum odds, each-way and accumulator offers, Betfair's Expert Fee
(irrelevant below £25k a year), and in-play markets.

## Paper matched-betting agent (runs on its own)

```bash
python3 -m paperbet.agent run      # one cycle: settle, pick, book, report
python3 -m paperbet.agent report
python3 -m paperbet.agent run --profile betfair   # parallel agent laying at Betfair 5%
python3 -m paperbet.agent demo --start 2026-11-06 --weeks 6 --state-dir /tmp/demo
```

`demo` replays past weeks of this season with a fresh £100: at each Tuesday
and Friday it only sees the next few days' matches and results already played.
A 6-week replay from 6 Nov 2026 is saved in
[`agent_state/demo/DEMO.md`](agent_state/demo/DEMO.md).

Twice a week (after football-data.co.uk publishes Tuesday and Friday
fixtures) the agent settles finished paper bets against real results, then
works through its offers: one £10-bet-get-£20 sign-up per UK bookmaker in the
data, free bets once their qualifier settles, and occasional assumed £5
reloads. For each it picks the real upcoming match that loses least (or
keeps most) across UK and European leagues, sizes the Betfair lay, and books it on paper from a £100
bankroll. State, a bet log and `REPORT.md` live in `agent_state/`.

Prices and results are real; the offers and account restrictions are
assumptions. It never places a bet. The picks it lists are a shortlist you
could follow by hand if you take real offers.

## Real historical odds (no key needed)

```bash
python3 -m paperbet.feeds.footballdata          # downloads into data/
python3 -m paperbet.simulate --historical data/*.csv --runs 50
```

Replays real UK football matches from [football-data.co.uk](https://www.football-data.co.uk/)
(Premier League, Championship, League One, Scottish Premiership, Aug 2024 to
Dec 2026; Betfair Exchange prices only exist from 2024/25). Bookmakers:
Bet365, Bwin, Betfair Sportsbook, William Hill. Results are the real results.
Options: `--closing` (closing prices), `--exchange-commission 0.02` (what if
a 2% exchange matched Betfair's price), `--lay-ticks 2`.

Limits: one price snapshot per match (Friday or Tuesday afternoon), Betfair
back prices only (lay assumed 1 tick above), no liquidity, and only 4
bookmakers, so only 4 sign-up offers. Exchange prices more than 5% from the
bookmaker consensus are treated as stale and dropped.

### Results: £100 bankroll, 2,682 real matches, 50 runs

| Scenario | Median profit | 5th to 95th pct |
|---|---|---|
| Matched betting + arbs, Betfair 5% | £208.84 | £121 to £296 |
| of which bookmaker arbs | £0.32 | £0 to £17 |
| Arbs only, at a 2% exchange | £2.87 | -£34 to £7 |
| Arbs only, closing prices | £6.20 | £1 to £25 |

Real-price economics of matched betting at Betfair's 5%, best of the 4
bookmakers on each matchday: a £10 qualifying bet costs a median **62p**, and
a £10 free bet locks in a median **£6.86** (69%), lower than the simulation's
~£7.90 because real bookmaker prices sit further below the exchange.

**Bookmaker-vs-exchange arbs essentially don't exist in these snapshots.**
Across 2.4 seasons and four leagues, under 1% of selections showed a 0.5%+ arb
after Betfair commission, mostly in League One and Scotland where exchange
liquidity is thin.

## Live prices (paper only, needs a key)

`python3 -m paperbet.scan` reads live UK prices from The Odds API (UK
bookmakers plus Betfair and Matchbook lay prices) and appends every arb it
finds to `results/live_arbs_log.csv`. It bets nothing. It needs a free Odds
API key, from `ODDS_API_KEY` or a network secret sending `x-api-key` to
`api.the-odds-api.com`. Smarkets' API refuses cloud servers and Betfair's needs
a logged-in session, so neither is connected directly.

## Simulated results: £100 bankroll, 8 weeks, 100 runs (synthetic prices)

Saved in [`results/delayed_all`](results/delayed_all/report.txt) and
[`results/live_arbs`](results/live_arbs/report.txt).

| Strategy | Median profit | 5th to 95th percentile | Trades |
|---|---|---|---|
| Matched betting | £340.93 | £300 to £402 | 97 |
| Bookmaker vs exchange arbs | £11.82 | -£52 to £75 | 25 |
| Cross-exchange arbs | £8.27 | £5 to £12 | 31 |
| **All three together** | **£358.16** | £291 to £437 | |

- About 60% of the matched betting profit is one-off sign-up offers (about
  £209 in the logged run). Reload offers added about £137 over 8 weeks, roughly
  £70 a month, and that falls as accounts get restricted.
- £100 is the binding limit: matched betting skipped about 70 offers for lack
  of free cash. With £300 it made £381 and skipped 9.
- Arbs are barely worth it. With the free delayed Betfair key, 60% of arbs
  are gone before we act. A £299 live key lifts arb profit from about £20 to
  about £23 over 8 weeks in this model, which doesn't pay for itself.
- Bookmaker arbs carry the tail risk: when a bookmaker voids the back bet,
  the exchange lay is left unhedged, which is where the -£52 5th percentile
  comes from.

## Agent role graph

`python3 tools/agent_graph.py` writes `graph/agent_graph.html` (open in a
browser) and `graph/graph.json`. It maps the agent's six role steps to the
functions that carry them out and the data they use. Code links are read from
the source; role links are declared, and drawn dashed. Re-run it after
changing the code: it fails if a role step points at a function that no
longer exists.

## Quant maths and the real-odds study

`paperbet/quant.py` (no dependencies, tested in `tests/test_quant.py`) holds the
probability and risk maths: margin removal (multiplicative, power, Shin),
expected value, closing line value, Kelly and its growth rate, gambler's ruin,
a bankroll Monte Carlo, drawdowns, VaR and expected shortfall, t-stats, bets
needed to prove an edge, probabilistic and deflated Sharpe, exchange spread
in ticks, a weighted-mid fair price, and the expected value of an arb once
stale prices and voided bets are counted.

It is wired in three places:
- The simulator now skips a bookmaker arb unless its *expected* profit, after
  the chance the price has gone and the chance the bookmaker voids the back
  bet, is at least 20p (it used to look at the headline margin only). Reports
  add value at risk and the average of the worst 5% of runs.
- The paper agent's report checks realised profit against what was locked in,
  and profit per £1 of capital tied up.
- `python3 -m paperbet.study data/*.csv --out results/study` runs four tests on
  real odds: which margin-removal method is most accurate, the
  favourite-longshot bias, value betting against Pinnacle's margin-free price
  (graded by deflated Sharpe and closing line value), and Kelly vs flat staking.
  Results from 14,618 matches (2022/23 to 2025/26) are in `results/study/`.

## Comparing matched betting strategies (`paperbet.mb_compare`)

`python3 -m paperbet.mb_compare data/*_2425.csv data/*_2526.csv data/*_2627.csv --runs 500 --days 56 --bank 100`

Runs ten matched betting strategies side by side on real closing odds (bookmaker prices and Betfair Exchange), 500 runs each, with every strategy facing the same start date and offer list in a given run. The offer list (35 UK bookmakers, £10-£50 sign-up free bets), reload frequency, restriction risk and slippage are assumptions, drawn afresh each run. Results are in `results/mb_compare/` for 8 weeks and 6 months, with £100 and £250 banks.

Findings (Dec 2026): laying at Smarkets (2%) beats Betfair (5%) in about 85-90% of paired runs (+£35 over 8 weeks, +£70 over 6 months). Free bets at odds 6-15 lose because a £100 bank can't cover the lay liability. Biggest-offers-first only helps with a bigger bank. Sign-ups alone are worth about £600 at about £50 an hour; reloads roughly double the total over 6 months but at about £13-16 an hour, and depend most on the assumptions.

## Risk checks (`paperbet/risk.py`, `RISKS.md`), 21 Dec 2026

Pre-bet checks for the things that break a matched bet: palpable-error prices, rule mismatches between bookmaker and
exchange, thin lay liquidity, stale prices and suspension near the start, exchange minimum stakes, restricted accounts,
and money left at operators whose funds are not protected. Also a gate that rejects web pages saved as odds files.
`python3 -m paperbet.risk agent_state agent_state_betfair` audits the live paper agents read-only. Since 21 Dec the agent
runs `check_matched_bet` before booking every bet (a failed check skips the bet and is noted in the report) and runs the
data gate on every download (a bad fixtures file stops the run before any state is saved). On the 12-month replay the
checks blocked nothing, so past results are unchanged.
