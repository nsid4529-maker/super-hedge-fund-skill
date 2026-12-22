# Takeover arbitrage (paper only, from 22 January 2027)

Follows the matched betting phase, which ends 21 January 2027. When a company agrees to be bought
for cash, its shares usually trade a little under the offer price until the deal completes. The
strategy buys that gap, but only when it is wide enough to pay for the deals that collapse.

**Status on 22 Dec 2026: 0 of 12 live UK deals pass.** Until one does, the money sits in cash.

## Rules

1. Firm, board-recommended, all-cash UK offers only.
2. Count every cost: 0.5% stamp duty (none on AIM), an assumed 0.1% to 1% bid-offer cost, 14 days' wait for payment.
3. Assume a collapse takes the shares back to their price before the bid. Assumed chance of that:
   1% if everything is cleared, 4% if holders have approved and routine approvals are left, 7% for a new
   offer holders haven't voted on, 12% if a regulator could really block it. A new offer that isn't final
   also gets credit for a 9% chance of being raised, by an assumed 5%.
4. Buy only if the expected gain beats 4% cash by at least 0.5% of the money put in.
5. At most 10% of the bank in one deal, never the same deal twice. The rest earns cash interest.
6. Hold to completion. If a deal collapses, sell at the first available price.
7. Skip any deal whose facts were last checked more than 7 days ago.
8. Review after 12 months or 20 closed deals, whichever is first. Stop if it is behind cash.

## Evidence

**Betting arbs are not worth running.** Best back price on each outcome across UK bookmakers,
18 leagues, 2024/25 to Dec 2026, dropping prices over 25% above average:

| Season | Matches | Arbs in pre-match prices | Arbs in closing prices |
|---|---|---|---|
| 2024/25 | 5,062 | 8 | 71 |
| 2025/26 | 6,544 | 2 | 20 |
| 2026/27 to date | 2,922 | 9 | 35 |

£100 staked on all 19 pre-match arbs would have made about £36 in total over 2.3 years, before missed
prices and account limits. The closing-price ones can't be relied on: prices recorded near kickoff may
not have been available at the same moment.

**Takeover arbitrage has earned little over cash recently.** Yearly return above T-bills, after fund fees:

| Fund (US-listed) | 2016-2020 | 2021-Nov 2026 |
|---|---|---|
| MERFX | +3.6% | -0.1% |
| MNA | +3.1% | -1.2% |
| GABCX | +1.7% | +1.4% |
| MRGR | +1.1% | +1.7% |
| ARB | not running | +0.8% |

Since 2021 the average is about +0.5% a year and none of the five is statistically distinguishable from zero.

**There is no UK backtest.** Yahoo removes most companies once they are bought, so a test on free data would
see mainly the deals that failed or are still open. That is why this runs on paper first.

**Collapse rate.** The Takeover Panel's 2024-25 report counts 5 lapsed and 1 withdrawn of 54 resolved offers,
and 5 of 60 the year before: 9.6% together, including hostile and rival bids. In a study of European cash bids
from 1997 to 2005 (below), 12 of 171 friendly bids failed (7%) against 15 of 41 others (37%). That sets the
7% for new offers and supports the friendly-only rule. The 1%, 4% and 12% are still judgements.
The result barely depends on it: at a flat 7% for every deal only Ramsdens passes, and at a flat 2% only Ramsdens and First Tin do.

**The 2010 Stockholm thesis (Rohani and Wanzelius) reports far higher returns: 2.3% to 3.2% a month above the
market model on 212 European cash bids, 1997 to 2005.** Not used as a forecast, because:

- Returns are before all trading costs, and assume equal-weighted daily rebalancing across few deals.
- The gaps have shrunk. [Jetley and Ji (2010)](https://econpapers.repec.org/RePEc:taf:ufajxx:v:66:y:2010:i:2:p:54-68)
  found the median first-day gap in the US fell from 4.1-7.9% before 2001 to 1.7-2.6% after.
- It is an outlier. The thesis's own table lists 0.2% a month for Sweden, 0.3% to 1.5% for the US and 0.6% for
  the UK. [A later version of the UK paper](https://efmaefm.org/0efmameetings/efma%20annual%20meetings/2008-Athens/papers/Nguyen1.pdf)
  (975 deals, 1987 to 2006) gives about 0.9%, with no after-cost figure.
- Without per-deal prices or outcomes in the appendix, it can't be replicated or used as a UK backtest.

What it does change: the 7% collapse rate for new offers, and the case for checking new offers within days (it buys
two days after the announcement). Shorting expected failures lost money there (-1.4% a month), so this never shorts.
That is also a warning: the 103 deals its model rejected rose on average, so a filter like this one can be too strict.

Its failure model isn't used. It needs the bidder's market value, which private equity bidders don't have, and it ignores
competition reviews, the main open risk in several of today's deals.

## Simulated year (£100, 5,000 runs each)

`simulate.py` draws a year of UK offers and applies the buying rule unchanged. Cash alone ends at £104.00.

| Who is right about risk when a gap is wide? | Average end | 5% to 95% of years | Years behind cash |
|---|---|---|---|
| The market: a wide gap means a riskier deal | £103.97 | £98.41 to £107.90 | 41% |
| Halfway between | £104.72 | £99.84 to £108.27 | 30% |
| This strategy's collapse chances | £105.38 | £101.26 to £108.60 | 20% |

- About 5 deals bought a year. The gain over cash grows in proportion to the bank if there is no commission.
  At £3 a trade the £100 bank loses about £15 to £17 a year against cash.
- Adding £100 a month (£1,200 in all): cash ends at £1,226, the strategy at £1,227 to £1,234 on average.
- Real inputs: number of offers, share raised, falls on collapse, stamp duty, cash rate, recent fund returns.
  Assumed inputs: deal length, spread of gaps, share eligible, trading costs, regulator risk. The median gap is from
  US data. See the top of `simulate.py`. This shows what the assumptions imply. It is not evidence of an edge.
- Real check: £100 in five US takeover funds over all 300 twelve-month stretches since December 2020 ended £0.36
  ahead of T-bills on average, was behind in 42% of them, and ranged from £92.36 to £112.78. The stretches overlap.

## Watch: Ramsdens (AIM: RFX)

FirstCash is paying 675p; the shares are 634p. The gap pays 6.1% if it completes and loses about 29% if it
doesn't, so it breaks even at a 12% collapse chance. The CMA's phase 1 decision is due 22 December 2026.
If it clears, change `risk` to `routine` in `deals.csv` and rescan: at 21 December's price it would pass
(+2.9% over cash), but the price will probably jump first.

## Use

```
python3 arb.py scan     # rank live deals, change nothing; add new firm offers within days of announcement
python3 arb.py run      # from 22 Jan 2027: settle, buy, update state/
python3 simulate.py       # simulated year against cash
python3 -m pytest tests
```

`deals.csv` is maintained by hand from each deal's announcements. Prices come from Yahoo. Record finished
deals in `state/outcomes.csv` (`ticker,date,price_p,result`). `state/returns.csv` compares equity with cash.
`state/state.json` also follows every rejected deal to its end, to show whether the rule is too strict.
Several deal facts come from news summaries, not the scheme documents (see the `source` column); check the
primary document before any paper buy.
