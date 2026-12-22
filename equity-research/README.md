# Share Fund: researched long/short shares (paper only)

£100 of pretend money. It buys companies whose businesses look stronger than their price and bets against ones that look
weaker. Picks come from reading results, industries and management, not from a formula.

Siddarth's request, 22 December 2026: "one fund for matched betting and one for all shares to stay liquid. Build out a typical
l/s equity - arb is limited so just focus on deep research on industry trends, financials, management, what historical data has
showed us etc". Read here as a long/short share fund, with a world tracker as the comparison and not a holding.

## Files

| File | What it is |
|---|---|
| `portfolio.csv` | Every trade: side, size, date decided, 12-month values, reasons, and what would prove it wrong |
| `ledger.py` | Replays the trades at real closing prices and writes `state/` |
| `state/returns.csv` | One line per US trading day: `date`, `equity`, `open_exposure`, profit by side, and the comparisons |
| `state/state.json` | `equity`, `open_exposure`, `alerts`, and `positions` (`ticker`, `name`, `side`, `value`, `profit`) |
| `notes/` | The research, by industry, with sources and what could not be verified |
| `screen.py`, `screen.csv`, `screen_small.csv` | A first pass over 396 S&P 500 companies and 798 small ones, used to decide where to look |

```
python3 equity-research/ledger.py
python3 -m pytest -q equity-research/tests
```

## Rules

- **Size:** longs at most 80% of the fund, shorts at most 35%; one long at most 10%, one short at most 6%.
- **Fills:** at the first US close after a decision, so never at a price already known.
- **Changes:** to close a trade, fill in `exit_decided`. To resize, close it and add a new row. Never edit an old row's date or size.
- **Review a position** when a "what would prove it wrong" fact happens, a long falls 20%, or a short rises 15%. Halve or close a
  short that rises 30%. The ledger prints these; it never trades by itself.
- **Fund losses:** halve positions at 12% below the peak. At 20%, close the shorts and move to a tracker or cash.

## Costs charged

0.175% each way on longs, 0.1% each way on shorts, 10.5% a year to hold a short, 0.5% of a short's profit or loss, 15% tax on dividends
received, and dividends owed in full on shorts. The fund's own cash earns nothing. Trading 212 publishes two conflicting short rates,
so the higher one is charged and `equity_at_low_financing` shows the result at the lower one, 1.6%.

## What to expect

- **It has not been backtested.** Picks made today with today's knowledge can only be tested fairly from today.
- An earlier rules-only fund on the same market failed: Sharpe over cash 0.11 before full costs.
- Today's mix over the last 10 years moved about 0.5% for each 1% in world shares, with 13% volatility. It would have fallen about 13%
  in the 2020 crash. These describe risk only: the past return of shares chosen today is hindsight.
- A 50% market crash would cost about 27%, close to the 30% limit before any bad picks.
- Even a real 3% a year edge would take decades to prove statistically. Judge the reasons as well as the profit.

## Known gaps

- `screen.csv` uses 18 December prices, year-end debt, and share counts that are wrong after recent mergers (SKYD, SWKS, WAT). Its
  ratios for those companies, and for IP, MLM, MPC and ALB, should not be used.
- Tariff refunds flatter recent profits at importers such as TPR and DECK.
- No current short interest or borrowing cost was found for TSCO, TRV or INTC. SKYD's EBITDA is an outside estimate.
- ICE, V, CRM and TRV came from the separate [research round](https://claude.ai/artifact/W4gWDAXW88Zwk9k2pviB6x) and have no low/base/high values yet.
- Alphabet was left out: it owns part of Anthropic, which makes the AI doing this research. Nvidia was left out over its financial-control problems.

## Simulated year (added 22 December 2026)

`python3 simulate.py --cache DIR` strings together random 21-day blocks from the last ten years, 20,000 times. World shares are assumed to earn 8% a year and cash 4%. Past average returns are not used, because the companies were chosen with hindsight.

```
20000 years, 2510 real days, seed 1. Betas: fund 0.50, small companies 1.18
fund, no skill               avg £101.51  median £101.09  90% £86 to £119  lose money  46%  below cash  62%  below world  70%  lose 30%+  0.0%  30% fall on the way  0.1%
world tracker                avg £107.80  median £107.84  90% £84 to £131  lose money  28%  below cash  39%  below world   0%  lose 30%+  0.5%  30% fall on the way  2.8%
31 small companies           avg £107.71  median £105.89  90% £71 to £150  lose money  40%  below cash  47%  below world  56%  lose 30%+  4.5%  30% fall on the way 15.9%
one small company (Monarch)  avg £107.95  median £103.64  90% £49 to £179  lose money  46%  below cash  50%  below world  56%  lose 30%+ 14.2%  30% fall on the way 40.8%
fund, halfway                avg £104.68  median £104.20  90% £88 to £123  lose money  34%  below cash  49%  below world  60%  lose 30%+  0.0%  30% fall on the way  0.0%
fund, our values             avg £107.85  median £107.39  90% £91 to £127  lose money  24%  below cash  37%  below world  47%  lose 30%+  0.0%  30% fall on the way  0.0%
```

The last ten years include 2020 but not a 2008-style crash, and only companies that survived, so large losses are likelier than shown, above all for small companies.
