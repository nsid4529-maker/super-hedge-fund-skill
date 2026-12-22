# Share Fund: researched shares plus a world tracker (paper only)

£500 of pretend money a month. 68% goes into 10 researched companies, 31% into a world shares tracker (ACWI)
and about 1% stays in cash for costs and crash cover. Picks come from reading results, industries and management, not from a formula.

Siddarth's request, 22 December 2026: "one fund for matched betting and one for all shares to stay liquid. Build out a typical
l/s equity - arb is limited so just focus on deep research on industry trends, financials, management, what historical data has
showed us etc". It began as a long/short share fund. On 22 December at 12:52 PM, before anything filled, Siddarth chose "Add a tracker,
keep crash cover": the bets against Martin Marietta, Intel and Skydance were dropped, and spare cash went into the tracker. The tracker
is now both a holding and the comparison. The ledger can still hold shorts, but there are none.

Siddarth, 22 December 2026, 12:40 PM: "Rebalancing should happen bimonthly. Total portfolio contribution is 500 per month - assess on
paper for a month. Have views on returns". Read here as rebalancing twice a month and £500 a month into this fund. The trial runs from
22 December to 22 January.

## Files

| File | What it is |
|---|---|
| `portfolio.csv` | Every trade: side, size, date decided, 12-month values, reasons, and what would prove it wrong |
| `plan.csv` | Money paid in and rebalancing dates. **Add the next lines after the trial review on 22 January** |
| `ledger.py` | Replays the trades at real closing prices and writes `state/` |
| `hedges.csv`, `hedges.py` | Crash cover: a put on the S&P 500 and a credit default swap (CDS) index, with how each is priced |
| `marks.csv` | Implied volatility and CDS spreads typed in from the linked pages. **Needs new lines every week** |
| `simulate.py` | The simulated year below |
| `compare.py` | The fund against the S&P 500, Nasdaq 100, FTSE 100 and world shares, split by what the market did |
| `stress.py` | What company-specific shocks would cost |
| `state/returns.csv` | One line per US trading day: `date`, `equity`, `open_exposure`, profit by side, and the comparisons |
| `state/state.json` | `equity`, `open_exposure`, `alerts`, and `positions` (`ticker`, `name`, `side`, `value`, `profit`) |
| `value/` | Monte Carlo of what each company is worth: `inputs.csv` (ranges and reasons), `value.py`, `report.py`, `REPORT.md`. Needs scipy and saved Yahoo price files |
| `float.csv` | Free float and short interest for each company, with dates. See `notes/2026-12-22/free_float.md` |
| `notes/` | The research, by industry, with sources and what could not be verified |
| `screen.py`, `screen.csv`, `screen_small.csv` | A first pass over 396 S&P 500 companies and 798 small ones, used to decide where to look |

```
python3 equity-research/ledger.py
python3 -m pytest -q equity-research/tests
```

## Rules

- **Size:** longs at most 80% of the fund, shorts at most 35%; one long at most 10%, one short at most 6%. The tracker is exempt.
- **Cash:** at least 1% is left uninvested. If costs or cover use it up, the ledger sells some tracker.
- **Free float:** no short if more than 20% of the shares that really trade are already sold short. Skydance broke this and was dropped.
- **Fills:** at the first US close after a decision, so never at a price already known.
- **Rebalancing:** on the 7th and 22nd, at the first US close on or after. Holdings within 5% of their target size are left alone.
- **Profit** is judged on `index`, which starts at 100 and ignores money paid in.
- **Changes:** to close a trade, fill in `exit_decided`. To resize, close it and add a new row. Never edit an old row's date or size.
- **Review a position** when a "what would prove it wrong" fact happens, a long falls 20%, or a short rises 15%. Halve or close a
  short that rises 30%. The ledger prints these; it never trades by itself.
- **Fund losses:** at 20% below the peak, close any shorts and move to a tracker or cash. That line would be reached in about 1 year in 10,
  and the simulations below do not apply it. Siddarth agreed on 22 December to drop an earlier rule that halved positions at 12%, which
  would have triggered in about 4 years in 10.

## Crash cover (added 22 December 2026)

Siddarth's request: "Add CDSs to the portfolio as well with options etc".

| Position | Covers | Cost | Pays when |
|---|---|---|---|
| S&P 500 put, strike 10% below the price, June 2027 | 25% of the fund | about 0.45% of the fund per six months | US shares fall more than 10% |
| CDS on 125 investment-grade US companies, December 2031 | 50% of the fund | 0.29% of the fund a year, plus about 0.29% of ageing | The market fears more company defaults |

- **Neither can be bought for real at £100.** One S&P 500 put covers 100 shares, about £57,000. CDS trade between institutions, with
  examples in [Markit's own primer](https://cdn.ihsmarkit.com/www/pdf/1221/CDS-Indices-Primer---2021.pdf) at $10m.
- **Pricing.** Puts use Black-Scholes with dividends, from [Columbia's notes](https://www.columbia.edu/~mh2078/FoundationsFE/BlackScholes.pdf),
  which warn that real prices jump and that lower strikes cost more. The strike adjustment is assumed, since no free quotes by strike were
  found. The CDS uses its quoted spread, a constant default chance and 40% recovery.
- **[Araneda's CDS pricing paper](https://academic.oup.com/imaman/article/37/4/1121/8221730)** links default to a share's volatility. It
  tests nothing on market data, so the quoted spread is used instead of its model.
- **[A yield curve forecasting paper](https://ri.conicet.gov.ar/server/api/core/bitstreams/ee9679f9-2e8b-45f5-bc07-daa950d7bc66/content)**
  (Hevia and others, 2012) was read and not used: it forecasts US government bond yields up to 2000, and this fund holds no bonds.
- **Replace** the put with 90 days left, and the CDS after six months. The ledger prints a reminder, and another if a mark is over 8 days old.
- **Left out: a CDS on Skydance.** The last level found was 573bp on 13 October, and its bonds have recovered since. **Also left out: puts in place of the shorts.** They avoid the 10.5% fee but cost 15 to 17% of the shares covered
  every six months.
- Buying cover usually lowers returns: a [simulated US portfolio with 10% puts](https://www.msci.com/research-and-insights/blog-post/did-hedging-tail-risk-pay-off)
  made 5.4% a year against 8.3% without, 2007 to 2019.

## Costs charged

0.175% each way on longs, 0.1% each way on shorts, 10.5% a year to hold a short, 0.5% of a short's profit or loss, 15% tax on dividends
received, and dividends owed in full on shorts. The fund's own cash earns nothing. Trading 212 publishes two conflicting short rates,
so the higher one is charged and `equity_at_low_financing` shows the result at the lower one, 1.6%.

## What to expect

- **It has not been backtested.** Picks made today with today's knowledge can only be tested fairly from today.
- An earlier rules-only fund on the same market failed: Sharpe over cash 0.11 before full costs.
- Today's mix moved about 0.94% for each 1% in world shares over the last 10 years. That describes risk only: the past return of shares
  chosen today is hindsight.
- A 50% market crash would cost an estimated 31% with the crash cover and 47% without. **Both are over the 30% limit**, before any bad picks.
- Even a real 3% a year edge would take decades to prove statistically. Judge the reasons as well as the profit.

## Known gaps

- `screen.csv` uses 18 December prices, year-end debt, and share counts that are wrong after recent mergers (SKYD, SWKS, WAT). Its
  ratios for those companies, and for IP, MLM, MPC and ALB, should not be used.
- Tariff refunds flatter recent profits at importers such as TPR and DECK.
- No borrowing cost was found for any short. SKYD's EBITDA is an outside estimate.
- ICE, V, CRM and TRV came from the separate [research round](https://claude.ai/artifact/W4gWDAXW88Zwk9k2pviB6x) and had no values at first. They were added on 22 December from consensus profit per share and a judged multiple:
  ICE $9.96 for 2028, V $17.16 for 2028, CRM $18.46 for the year to January 2029, TRV $31.72 for 2028 ([source](https://tgmcharts.com/stocks/ICE/forward-pe-ratio)).
- **Dropped before they filled, by Siddarth's choice on 22 December:** Salesforce, which [owns part of Anthropic](https://www.tikr.com/blog/salesforces-forward-p-e-is-12x-less-than-half-its-5-year-average-of-27x-is-the-discount-earned?tlnk=yf-261209-wjc4j252)
  as Alphabet does, and the Travelers and Tractor Supply shorts, which on our values lose money after the 10.5% fee.
- Alphabet was left out: it owns part of Anthropic, which makes the AI doing this research. The tracker may hold either by its index's rules. Nvidia was left out over its financial-control problems.

## Simulated year (added 22 December 2026)

`python3 simulate.py --cache DIR` strings together random 21-day blocks from the last ten years, 20,000 times. World shares are assumed to earn 8% a year and cash 4%. Past average returns are not used, because the companies were chosen with hindsight.

```
Our 12-month view, in dollars, with dividends and yearly holding costs. Contribution is to the fund:
  BKNG  long  view +24.6%  after costs +24.1%  contribution +1.93%
  ICE   long  view  +8.6%  after costs  +8.1%  contribution +0.65%
  LMT   long  view  +9.2%  after costs  +8.5%  contribution +0.68%
  MCK   long  view  +5.6%  after costs  +5.2%  contribution +0.42%
  LLY   long  view  +7.6%  after costs  +7.2%  contribution +0.57%
  EME   long  view  +6.8%  after costs  +6.4%  contribution +0.45%
  V     long  view  +3.3%  after costs  +2.8%  contribution +0.20%
  TPR   long  view +17.1%  after costs +16.6%  contribution +1.16%
  INTU  long  view +28.9%  after costs +28.3%  contribution +1.13%
  DECK  long  view +23.5%  after costs +23.2%  contribution +0.70%
  ACWI  long  view  +8.0%  after costs  +7.5%  contribution +2.31%
  all +10.18%
20000 years, 2510 real days, seed 1. Betas: fund 0.94, small companies 1.18
fund, no skill               avg £107.21  median £106.98  90% £84 to £131  lose money  30%  below cash  41%  worst 1% £73  below world  54%  lose 30%+  0.6%  30% fall on the way  3.7%
  with put, no skill         avg £106.65  median £106.19  90% £84 to £130  lose money  32%  below cash  43%  worst 1% £75  below world  57%  lose 30%+  0.4%  30% fall on the way  1.7%
  with CDS, no skill         avg £106.63  median £106.40  90% £83 to £130  lose money  31%  below cash  43%  worst 1% £72  below world  58%  lose 30%+  0.6%  30% fall on the way  2.8%
  with both, no skill        avg £106.07  median £105.59  90% £84 to £129  lose money  33%  below cash  45%  worst 1% £75  below world  60%  lose 30%+  0.4%  30% fall on the way  1.4%
world tracker                avg £107.80  median £107.84  90% £84 to £131  lose money  28%  below cash  39%  worst 1% £73  below world   0%  lose 30%+  0.5%  30% fall on the way  2.8%
31 small companies           avg £107.71  median £105.89  90% £71 to £150  lose money  40%  below cash  47%  worst 1% £58  below world  56%  lose 30%+  4.5%  30% fall on the way 15.9%
one small company (Monarch)  avg £107.95  median £103.64  90% £49 to £179  lose money  46%  below cash  50%  worst 1% £27  below world  56%  lose 30%+ 14.2%  30% fall on the way 40.8%
fund, halfway                avg £108.70  median £108.46  90% £85 to £133  lose money  27%  below cash  37%  worst 1% £74  below world  46%  lose 30%+  0.5%  30% fall on the way  3.5%
fund, our values             avg £110.18  median £109.94  90% £86 to £135  lose money  24%  below cash  33%  worst 1% £74  below world  38%  lose 30%+  0.5%  30% fall on the way  3.3%
  with put, our values       avg £109.62  median £109.15  90% £87 to £134  lose money  25%  below cash  35%  worst 1% £77  below world  40%  lose 30%+  0.3%  30% fall on the way  1.3%
  with CDS, our values       avg £109.60  median £109.36  90% £86 to £134  lose money  25%  below cash  35%  worst 1% £74  below world  40%  lose 30%+  0.5%  30% fall on the way  2.5%
  with both, our values      avg £109.04  median £108.53  90% £86 to £133  lose money  26%  below cash  37%  worst 1% £77  below world  44%  lose 30%+  0.2%  30% fall on the way  1.0%
£500 paid in every month, fund with both covers. One month, then a year (£6000 paid in):
  with both, no skill    month avg £500  90% £475 to £527  below paid in 47%
  with both, no skill    year  avg £6207  90% £5406 to £7026  below paid in 33%
                         beats the world tracker in 35% of months
  with both, our values  month avg £501  90% £476 to £528  below paid in 44%
  with both, our values  year  avg £6304  90% £5477 to £7150  below paid in 27%
                         beats the world tracker in 40% of months
  world tracker          month avg £503  90% £473 to £529  below paid in 39%
  world tracker          year  avg £6251  90% £5412 to £7047  below paid in 30%
One crash, steady over three months, at the fund's own beta and before any bad picks:
  shares fall 20%: fund -18.8  put +2.1  CDS +1.0
  shares fall 35%: fund -32.9  put +5.5  CDS +2.9
  shares fall 50%: fund -47.0  put +9.2  CDS +6.7
```

The last ten years include 2020 but not a 2008-style crash, and only companies that survived, so large losses are likelier than shown, above all for small companies.

The put and CDS cost the average year about £1.10 together. The link between CDS spreads and shares is assumed, because no free spread history was found.

## Two papers sent on 22 December

- [Language models and share forecasts](https://arxiv.org/pdf/2605.05211) (Zhang and Zhang, 2026): published results are often flattered by leaked future data,
  short test periods and missing costs. It supports judging these picks only from the day they were made, after costs.
- [Hedge funds and bank risk](https://orbi.uliege.be/bitstream/2268/335603/1/hedge_funds_systemic_risk_FINAL.pdf) (Hambuckers and Hubner): long/short share funds have
  some of the strongest links to banks' extreme losses. It supports the crash cover, but says nothing about which shares to pick.

## Against the major indexes (22 December 2026)

Siddarth: "Compare against major indexes - it has to been the major index under all scenarios". **No version does.** A fund that falls less than the
market also rises less, and one built to rise with it falls with it. Before the tracker was added, the fund beat world shares in 38% of
simulated years on the middle view, and lost about 8% in a 50% crash. The ledger now tracks all four indexes with the same payments.

The FTSE 100 figures flatter the FTSE in crashes: London closes before New York, which makes its link to world shares look weaker than it is.

```
== picks no better than average ==
as held                    avg £106.1  90% £84 to £129  worst 1% £75  falls on the way: 12% 44%  20% 12%  30% 1.4%
no cover                   avg £107.2  90% £84 to £131  worst 1% £73  falls on the way: 12% 48%  20% 14%  30% 3.7%
S&P 500                    avg £107.9  90% £83 to £133  worst 1% £72  falls on the way: 12% 55%  20% 18%  30% 3.4%
Nasdaq 100                 avg £108.8  90% £78 to £144  worst 1% £67  falls on the way: 12% 83%  20% 37%  30% 8.5%
FTSE 100                   avg £106.2  90% £81 to £129  worst 1% £67  falls on the way: 12% 40%  20% 13%  30% 6.0%
World                      avg £107.8  90% £84 to £131  worst 1% £73  falls on the way: 12% 46%  20% 14%  30% 2.8%
as held: chance of beating
  S&P 500 40%  Nasdaq 100 45%  FTSE 100 50%  World 40%  all four 16%
  world shares: fell 10%+ 64%  fell 0-10% 49%  rose 0-10% 39%  rose 10-20% 32%  rose 20%+ 27%
no cover: chance of beating
  S&P 500 46%  Nasdaq 100 48%  FTSE 100 53%  World 46%  all four 19%
  world shares: fell 10%+ 57%  fell 0-10% 54%  rose 0-10% 48%  rose 10-20% 41%  rose 20%+ 34%

== halfway ==
as held                    avg £107.6  90% £85 to £131  worst 1% £76  falls on the way: 12% 41%  20% 11%  30% 1.2%
no cover                   avg £108.7  90% £85 to £133  worst 1% £74  falls on the way: 12% 46%  20% 13%  30% 3.5%
S&P 500                    avg £107.9  90% £83 to £133  worst 1% £72  falls on the way: 12% 55%  20% 18%  30% 3.4%
Nasdaq 100                 avg £108.8  90% £78 to £144  worst 1% £67  falls on the way: 12% 83%  20% 37%  30% 8.5%
FTSE 100                   avg £106.2  90% £81 to £129  worst 1% £67  falls on the way: 12% 40%  20% 13%  30% 6.0%
World                      avg £107.8  90% £84 to £131  worst 1% £73  falls on the way: 12% 46%  20% 14%  30% 2.8%
as held: chance of beating
  S&P 500 48%  Nasdaq 100 49%  FTSE 100 55%  World 48%  all four 21%
  world shares: fell 10%+ 72%  fell 0-10% 58%  rose 0-10% 49%  rose 10-20% 41%  rose 20%+ 35%
no cover: chance of beating
  S&P 500 54%  Nasdaq 100 52%  FTSE 100 58%  World 54%  all four 25%
  world shares: fell 10%+ 65%  fell 0-10% 62%  rose 0-10% 57%  rose 10-20% 50%  rose 20%+ 43%

== our views right ==
as held                    avg £109.0  90% £86 to £133  worst 1% £77  falls on the way: 12% 39%  20% 11%  30% 1.0%
no cover                   avg £110.2  90% £86 to £135  worst 1% £74  falls on the way: 12% 44%  20% 13%  30% 3.3%
S&P 500                    avg £107.9  90% £83 to £133  worst 1% £72  falls on the way: 12% 55%  20% 18%  30% 3.4%
Nasdaq 100                 avg £108.8  90% £78 to £144  worst 1% £67  falls on the way: 12% 83%  20% 37%  30% 8.5%
FTSE 100                   avg £106.2  90% £81 to £129  worst 1% £67  falls on the way: 12% 40%  20% 13%  30% 6.0%
World                      avg £107.8  90% £84 to £131  worst 1% £73  falls on the way: 12% 46%  20% 14%  30% 2.8%
as held: chance of beating
  S&P 500 56%  Nasdaq 100 53%  FTSE 100 59%  World 56%  all four 27%
  world shares: fell 10%+ 78%  fell 0-10% 66%  rose 0-10% 57%  rose 10-20% 50%  rose 20%+ 43%
no cover: chance of beating
  S&P 500 62%  Nasdaq 100 56%  FTSE 100 63%  World 62%  all four 31%
  world shares: fell 10%+ 71%  fell 0-10% 71%  rose 0-10% 65%  rose 10-20% 59%  rose 20%+ 51%

share of years: fell 10%+ 10%  fell 0-10% 18%  rose 0-10% 28%  rose 10-20% 25%  rose 20%+ 19%
betas: S&P 500 1.03  Nasdaq 100 1.21  FTSE 100 0.54  World 1.00  fund 0.94
crash 20%: as held -16, without cover -19  S&P 500 -21  Nasdaq 100 -24  FTSE 100 -11  World -20
crash 35%: as held -24, without cover -33  S&P 500 -36  Nasdaq 100 -42  FTSE 100 -19  World -35
crash 50%: as held -31, without cover -47  S&P 500 -51  Nasdaq 100 -61  FTSE 100 -27  World -50
```

[Quantt's momentum guide](https://www.quantt.co.uk/resources/momentum-trading-guide) prompted a check of real momentum funds, monthly to November 2026,
with dividends, over rolling 12-month periods. MTUM beat the S&P 500 in 64% (14.0% against 13.7% a year since May 2013), SPMO in 60% (16.6% against 13.9%
since November 2015), and IWMO beat world shares in 62% (13.5% against 12.3% since December 2016). Even these lost to their index in about 4 years in 10.

## Company-specific stress test (22 December 2026)

```
Worst own move against us in ten years, and the cost to the fund:
  TPR   +7%  worst day -23% (-1.6%)  worst month -32% (-2.3%)
  BKNG  +8%  worst day -13% (-1.1%)  worst month -27% (-2.1%)
  LMT   +8%  worst day -12% (-0.9%)  worst month -24% (-1.9%)
  LLY   +8%  worst day -14% (-1.2%)  worst month -23% (-1.9%)
  EME   +7%  worst day -18% (-1.2%)  worst month -27% (-1.9%)
  MCK   +8%  worst day -13% (-1.0%)  worst month -22% (-1.7%)
  ICE   +8%  worst day -9% (-0.7%)  worst month -20% (-1.6%)
  INTU  +4%  worst day -20% (-0.8%)  worst month -38% (-1.5%)
  V     +7%  worst day -6% (-0.5%)  worst month -17% (-1.2%)
  DECK  +3%  worst day -20% (-0.6%)  worst month -38% (-1.1%)
  the three worst months at once -6.3%, all 10 at once -17.2%
Scenarios, market flat:
  Weight-loss drugs disappoint                         -4.8%
  AI replaces travel search and accounting software    -5.0%
  AI building boom stops                               -3.1%
  US card fees capped by law                           -2.1%
  Shoppers cut back                                    -6.2%
  Defence contracts cancelled                          -2.8%
  Accounting fraud at Booking                          -6.4%
Every pick halves: -34%. Largest single loss if a pick goes to zero: -8%.
One year of company-specific moves alone, 20000 years, average removed:
  as in the last ten years                           avg -0.0%  1 in 20 -10%  1 in 100 -14%  lose 12%+ 2.2%  20%+ 0.0%  30%+ 0.00%
  plus a 4% yearly chance of disaster at each        avg -1.3%  1 in 20 -12%  1 in 100 -16%  lose 12%+ 4.7%  20%+ 0.1%  30%+ 0.00%
```
