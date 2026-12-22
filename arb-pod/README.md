# Takeover arbitrage (paper only, from 22 January 2027)

Follows the matched betting phase, which ends 21 January 2027. When a company agrees to be bought
for cash, its shares usually trade a little under the offer price until the deal completes. The
strategy buys that gap, but only when it is wide enough to pay for the deals that collapse.

**Status on 22 Dec 2026: 0 of 12 live UK deals pass.** Until one does, the money sits in cash.

## Rules

1. Firm, board-recommended, all-cash UK offers only.
2. Count every cost: 0.5% stamp duty (none on AIM), an assumed 0.1% to 1% bid-offer cost, 14 days' wait for payment.
3. Assume a collapse takes the shares back to their price before the bid. Assumed chance of that:
   1% if everything is cleared, 4% if routine approvals are left, 12% if a regulator could really block it.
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
and 5 of 60 the year before: 9.6% together, including hostile and rival bids. The 1/4/12% split is a judgement.
The result barely depends on it: at a flat 2% for every deal, only Ramsdens passes on 22 December prices.

## Watch: Ramsdens (AIM: RFX)

FirstCash is paying 675p; the shares are 634p. The gap pays 6.1% if it completes and loses about 29% if it
doesn't, so it breaks even at a 12% collapse chance. The CMA's phase 1 decision is due 22 December 2026.
If it clears, change `risk` to `routine` in `deals.csv` and rescan: at 21 December's price it would pass
(+2.9% over cash), but the price will probably jump first.

## Use

```
python3 arb.py scan     # rank live deals, change nothing
python3 arb.py run      # from 22 Jan 2027: settle, buy, update state/
python3 -m pytest tests
```

`deals.csv` is maintained by hand from each deal's announcements. Prices come from Yahoo. Record finished
deals in `state/outcomes.csv` (`ticker,date,price_p,result`). `state/returns.csv` compares equity with cash.
Several deal facts come from news summaries, not the scheme documents (see the `source` column); check the
primary document before any paper buy.
