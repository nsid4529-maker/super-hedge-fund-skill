# paperbet: paper-only betting exchange simulator

A simulator for the UK betting exchange strategies in [RESEARCH.md](RESEARCH.md).
**Pretend money only.** There is no code that logs in to, or places bets with,
any bookmaker or exchange.

## Run it

```bash
cd betting-exchanges
python3 -m paperbet.simulate --bankroll 100 --days 56 --runs 100 --out results/my_run
python3 -m pytest            # 18 tests, no network needed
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

## Live prices (paper only)

`python3 -m paperbet.scan` reads live UK prices from The Odds API, which
covers UK bookmakers and exchanges (with Betfair and Matchbook lay prices),
and appends every arb it finds to `results/live_arbs_log.csv`. It bets
nothing. Each run costs one credit per sport; the free tier gives 500 a month.

It needs a free Odds API key, read from `ODDS_API_KEY` (or injected by the
cloud environment's network secret for `api.the-odds-api.com`).

Checked on 20 Dec 2026: Smarkets' API refuses requests from cloud servers
(Cloudflare block), and Betfair's API needs a logged-in session plus an app
key, so neither is connected directly yet.

## First results: £100 bankroll, 8 weeks, 100 runs (simulated prices)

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
