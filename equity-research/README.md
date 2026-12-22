# Share Fund: researched long/short shares (paper only)

£500 of pretend money a month. It buys companies whose businesses look stronger than their price and bets against ones that look
weaker. Picks come from reading results, industries and management, not from a formula.

Siddarth's request, 22 December 2026: "one fund for matched betting and one for all shares to stay liquid. Build out a typical
l/s equity - arb is limited so just focus on deep research on industry trends, financials, management, what historical data has
showed us etc". Read here as a long/short share fund, with a world tracker as the comparison and not a holding.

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
| `state/returns.csv` | One line per US trading day: `date`, `equity`, `open_exposure`, profit by side, and the comparisons |
| `state/state.json` | `equity`, `open_exposure`, `alerts`, and `positions` (`ticker`, `name`, `side`, `value`, `profit`) |
| `float.csv` | Free float and short interest for each company, with dates. See `notes/2026-12-22/free_float.md` |
| `notes/` | The research, by industry, with sources and what could not be verified |
| `screen.py`, `screen.csv`, `screen_small.csv` | A first pass over 396 S&P 500 companies and 798 small ones, used to decide where to look |

```
python3 equity-research/ledger.py
python3 -m pytest -q equity-research/tests
```

## Rules

- **Size:** longs at most 80% of the fund, shorts at most 35%; one long at most 10%, one short at most 6%.
- **Free float:** no short if more than 20% of the shares that really trade are already sold short. Skydance breaks this and is up for a decision.
- **Fills:** at the first US close after a decision, so never at a price already known.
- **Rebalancing:** on the 7th and 22nd, at the first US close on or after. Holdings within 5% of their target size are left alone.
- **Profit** is judged on `index`, which starts at 100 and ignores money paid in.
- **Changes:** to close a trade, fill in `exit_decided`. To resize, close it and add a new row. Never edit an old row's date or size.
- **Review a position** when a "what would prove it wrong" fact happens, a long falls 20%, or a short rises 15%. Halve or close a
  short that rises 30%. The ledger prints these; it never trades by itself.
- **Fund losses:** halve positions at 12% below the peak. At 20%, close the shorts and move to a tracker or cash.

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
- **Left out: a CDS on Skydance.** The last level found was 573bp on 13 October, and its bonds have recovered since. The fund already bets
  against the shares. **Also left out: puts in place of the shorts.** They avoid the 10.5% fee but cost 15 to 17% of the shares covered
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
- Today's mix over the last 10 years moved about 0.5% for each 1% in world shares, with 13% volatility. It would have fallen about 13%
  in the 2020 crash. These describe risk only: the past return of shares chosen today is hindsight.
- A 50% market crash would cost about 27%, close to the 30% limit before any bad picks. The crash cover cuts that by an estimated £16.
- Even a real 3% a year edge would take decades to prove statistically. Judge the reasons as well as the profit.

## Known gaps

- `screen.csv` uses 18 December prices, year-end debt, and share counts that are wrong after recent mergers (SKYD, SWKS, WAT). Its
  ratios for those companies, and for IP, MLM, MPC and ALB, should not be used.
- Tariff refunds flatter recent profits at importers such as TPR and DECK.
- No borrowing cost was found for any short. SKYD's EBITDA is an outside estimate.
- ICE, V, CRM and TRV came from the separate [research round](https://claude.ai/artifact/W4gWDAXW88Zwk9k2pviB6x) and had no values at first. They were added on 22 December from consensus profit per share and a judged multiple:
  ICE $9.96 for 2028, V $17.16 for 2028, CRM $18.46 for the year to January 2029, TRV $31.72 for 2028 ([source](https://tgmcharts.com/stocks/ICE/forward-pe-ratio)).
- **Dropped before they filled, by Siddarth's choice on 22 December:** Salesforce, which [owns part of Anthropic](https://www.tikr.com/blog/salesforces-forward-p-e-is-12x-less-than-half-its-5-year-average-of-27x-is-the-discount-earned?tlnk=yf-261209-wjc4j252)
  as Alphabet does, and the Travelers and Tractor Supply shorts, which on our values lose money after the 10.5% fee. Their share of the fund stays in cash.
- Alphabet was left out: it owns part of Anthropic, which makes the AI doing this research. Nvidia was left out over its financial-control problems.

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
  MLM   short view  -9.8%  after costs  -0.9%  contribution -0.05%
  INTC  short view -12.2%  after costs  +1.5%  contribution +0.06%
  SKYD  short view -10.5%  after costs  -0.2%  contribution -0.00%
  all +7.88%
20000 years, 2510 real days, seed 1. Betas: fund 0.48, small companies 1.18
fund, no skill               avg £102.53  median £102.13  90% £87 to £120  lose money  41%  below cash  58%  worst 1% £80  below world  67%  lose 30%+  0.0%  30% fall on the way  0.1%
  with put, no skill         avg £101.97  median £101.46  90% £87 to £119  lose money  44%  below cash  61%  worst 1% £81  below world  68%  lose 30%+  0.0%  30% fall on the way  0.1%
  with CDS, no skill         avg £101.95  median £101.52  90% £86 to £119  lose money  43%  below cash  60%  worst 1% £80  below world  68%  lose 30%+  0.0%  30% fall on the way  0.1%
  with both, no skill        avg £101.39  median £100.86  90% £87 to £118  lose money  46%  below cash  63%  worst 1% £81  below world  70%  lose 30%+  0.0%  30% fall on the way  0.1%
world tracker                avg £107.80  median £107.84  90% £84 to £131  lose money  28%  below cash  39%  worst 1% £73  below world   0%  lose 30%+  0.5%  30% fall on the way  2.8%
31 small companies           avg £107.71  median £105.89  90% £71 to £150  lose money  40%  below cash  47%  worst 1% £58  below world  56%  lose 30%+  4.5%  30% fall on the way 15.9%
one small company (Monarch)  avg £107.95  median £103.64  90% £49 to £179  lose money  46%  below cash  50%  worst 1% £27  below world  56%  lose 30%+ 14.2%  30% fall on the way 40.8%
fund, halfway                avg £105.20  median £104.79  90% £89 to £123  lose money  31%  below cash  47%  worst 1% £83  below world  57%  lose 30%+  0.0%  30% fall on the way  0.0%
fund, our values             avg £107.86  median £107.43  90% £91 to £126  lose money  23%  below cash  36%  worst 1% £85  below world  48%  lose 30%+  0.0%  30% fall on the way  0.0%
  with put, our values       avg £107.30  median £106.72  90% £92 to £125  lose money  24%  below cash  39%  worst 1% £86  below world  50%  lose 30%+  0.0%  30% fall on the way  0.0%
  with CDS, our values       avg £107.28  median £106.84  90% £91 to £125  lose money  24%  below cash  39%  worst 1% £85  below world  50%  lose 30%+  0.0%  30% fall on the way  0.0%
  with both, our values      avg £106.72  median £106.15  90% £91 to £124  lose money  26%  below cash  41%  worst 1% £86  below world  52%  lose 30%+  0.0%  30% fall on the way  0.0%
£500 paid in every month, fund with both covers. One month, then a year (£6000 paid in):
  with both, no skill    month avg £499  90% £479 to £519  below paid in 53%
  with both, no skill    year  avg £6054  90% £5494 to £6660  below paid in 45%
                         beats the world tracker in 37% of months
  with both, our values  month avg £501  90% £481 to £521  below paid in 46%
  with both, our values  year  avg £6228  90% £5651 to £6856  below paid in 27%
                         beats the world tracker in 42% of months
  world tracker          month avg £503  90% £473 to £529  below paid in 39%
  world tracker          year  avg £6251  90% £5412 to £7047  below paid in 30%
One crash, steady over three months, at the fund's own beta and before any bad picks:
  shares fall 20%: fund -9.7  put +2.1  CDS +1.0
  shares fall 35%: fund -16.9  put +5.5  CDS +2.9
  shares fall 50%: fund -24.1  put +9.2  CDS +6.7
```

The last ten years include 2020 but not a 2008-style crash, and only companies that survived, so large losses are likelier than shown, above all for small companies.

The put and CDS cost the average year about £1.10 together. The link between CDS spreads and shares is assumed, because no free spread history was found.

## Two papers sent on 22 December

- [Language models and share forecasts](https://arxiv.org/pdf/2605.05211) (Zhang and Zhang, 2026): published results are often flattered by leaked future data,
  short test periods and missing costs. It supports judging these picks only from the day they were made, after costs.
- [Hedge funds and bank risk](https://orbi.uliege.be/bitstream/2268/335603/1/hedge_funds_systemic_risk_FINAL.pdf) (Hambuckers and Hubner): long/short share funds have
  some of the strongest links to banks' extreme losses. It supports the crash cover, but says nothing about which shares to pick.
