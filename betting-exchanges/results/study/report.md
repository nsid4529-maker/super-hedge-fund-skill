# Quant study on real football odds

14,618 matches, 2022-07-29 to 2026-05-24, football-data.co.uk. Paper only.

## 1. Removing the margin: which method is most accurate?

| Prices | Matches | Avg margin | Method | Log loss | Brier |
|---|---|---|---|---|---|
| market average, closing | 14,618 | 5.6% | multiplicative | 0.99346 | 0.59336 |
| market average, closing | 14,618 | 5.6% | power | 0.99287 | 0.59305 |
| market average, closing | 14,618 | 5.6% | shin | 0.99293 | 0.59308 |
| Pinnacle, closing | 12,537 | 3.2% | multiplicative | 0.99221 | 0.59258 |
| Pinnacle, closing | 12,537 | 3.2% | power | 0.99194 | 0.59245 |
| Pinnacle, closing | 12,537 | 3.2% | shin | 0.99196 | 0.59246 |

## 2. Favourite-longshot bias (closing market average)

| Fair probability | Selections | Implied | Won | t | Back at Betfair close: return per £1 | t |
|---|---|---|---|---|---|---|
| 0%-10% | 875 | 7.6% | 5.4% | -2.89 | -10.3% | -0.54 |
| 10%-20% | 5,004 | 16.0% | 14.7% | -2.60 | -9.2% | -2.02 |
| 20%-30% | 17,969 | 26.0% | 25.4% | -1.74 | -5.4% | -3.05 |
| 30%-40% | 8,362 | 34.2% | 34.3% | 0.28 | -3.5% | -1.65 |
| 40%-50% | 5,492 | 44.6% | 45.6% | 1.48 | -1.7% | -0.82 |
| 50%-60% | 3,358 | 54.5% | 56.0% | 1.68 | -2.5% | -1.14 |
| 60%-70% | 1,686 | 64.4% | 66.4% | 1.73 | -2.4% | -0.98 |
| 70%-100% | 1,108 | 76.6% | 80.0% | 2.79 | 0.5% | 0.24 |

## 3. Value betting against Pinnacle's margin-free opening price

10 rules were tried (2 venues x 5 thresholds), so the chance that at least one looks significant by luck is 40%. Grade with the deflated Sharpe, and with closing line value (CLV) against Pinnacle's margin-free close.

| Venue | Min EV | Bets | Avg odds | Expected EV | Profit per £1 | t | Prob. edge > 0 | Deflated | CLV | CLV t | Bets needed (profit / CLV) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| bookmaker | 0% | 1,942 | 4.35 | 1.8% | -4.1% | -1.05 | 15% | 1% | 0.2% | 0.8 | n/a / 11294 |
| bookmaker | 2% | 574 | 6.06 | 4.2% | -2.2% | -0.25 | 40% | 4% | 1.1% | 2.1 | n/a / 487 |
| bookmaker | 4% | 213 | 7.64 | 6.7% | -7.4% | -0.48 | 32% | 2% | 1.2% | 1.2 | n/a / 535 |
| bookmaker | 6% | 95 | 9.10 | 9.1% | -25.3% | -1.14 | 17% | 1% | 3.4% | 2.1 | n/a / 85 |
| bookmaker | 8% | 44 | 10.18 | 11.7% | -60.2% | -2.25 | 12% | 2% | 3.1% | 1.2 | n/a / 122 |
| betfair | 0% | 644 | 6.90 | 2.4% | -4.4% | -0.50 | 31% | 2% | -1.7% | -3.2 | n/a / n/a |
| betfair | 2% | 252 | 9.14 | 5.0% | -15.9% | -1.08 | 17% | 1% | -0.1% | -0.1 | n/a / n/a |
| betfair | 4% | 126 | 10.24 | 7.1% | -43.5% | -2.52 | 4% | 0% | -0.2% | -0.1 | n/a / n/a |
| betfair | 6% | 68 | 12.10 | 8.9% | -42.2% | -1.55 | 13% | 1% | -0.6% | -0.2 | n/a / n/a |
| betfair | 8% | 28 | | | | | | | | | |

## 4. Staking £100 on the bookmaker rule at 4%+ (bets in date order)

| Plan | Final | Bets placed | Max drawdown | Longest run under water (bets) |
|---|---|---|---|---|
| flat £2 | £68.48 | 213 | -48.3% | 119 |
| quarter Kelly | £98.58 | 7 | -8.9% | 7 |
| half Kelly | £86.14 | 27 | -23.5% | 27 |
| full Kelly | £81.99 | 136 | -50.2% | 98 |

Caveats: UK bookmakers restrict accounts that win this way, usually within weeks, so the bookmaker rows overstate what anyone could stake. Kelly staking here replays bets one at a time although many run on the same day. Betfair opening prices are the back price only, with no liquidity shown.
