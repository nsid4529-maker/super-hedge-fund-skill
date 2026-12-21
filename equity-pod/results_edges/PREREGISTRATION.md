# Edge search: pre-registered tests (written 21 Dec 2026, before any of these results were run)

Rule for every test: fixed construction below, no parameter search. Earlier period = in-sample,
later period = held out. A candidate "survives" only if (1) it is positive in BOTH periods after costs,
(2) the held-out t-stat is above 2, and (3) the full-sample deflated Sharpe, counting all 20 trials
below, is above 90%. Anything else is reported as a failure, including near misses.

## Equity and other asset classes (6 trials)
E1. Index trend timing: hold the S&P 500 (GBP, total return) when its month-end price is above its
    10-month average, otherwise cash (SONIA). 0.1% cost per switch. Compare with buy and hold.
    In-sample 2008-2015, held out 2016-Nov 2026.
E2. Multi-asset trend (Faber): equal weight S&P 500, FTSE 100, US 7-10y Treasuries, US 20y+ Treasuries,
    gilts, gold (all GBP); each held only when above its 10-month average, else cash. Monthly, 0.1% per
    trade. Compare with equal-weight buy and hold. Same periods as E1.
E3. Residual momentum in the S&P 500 pod: replace 12-1 momentum by 12-1 residual return (on SPY beta,
    252-day window) divided by residual volatility; other three signals unchanged. In-sample Feb 2021-
    Dec 2022, held out 2023-Nov 2026 (the pod's existing periods). Judge the change in pod Sharpe.
E4. Net share issuance as a fifth pod signal (12-month change in split-adjusted shares; low issuance
    ranks best). Same periods as E3.
E5. Net share issuance alone, long/short with the pod's book rules. Same periods.
E6. Residual momentum alone, long/short with the pod's book rules. Same periods.

## Betting (14 trials) on football-data.co.uk, in-sample 2022/23-2024/25, held out 2025/26 and 2026/27
B1. Back 70%+ favourites at Betfair closing price, 2% commission (Smarkets-like). Flat £1.
B2. Lay sub-10% longshots at Betfair closing back price + 1 tick, 2% commission. Flat £1 lay stake.
B3. Kaunitz consensus rule: back where best UK bookmaker price > 1/(1/AvgOdds - 0.05), opening prices.
B4. Over/under 2.5 value: best UK bookmaker over/under price vs Pinnacle's margin-free opening price
    (Shin), bet if EV > 2%. Graded by Pinnacle close CLV too. (No Pinnacle in 2026/27: held out = 2025/26.)
B5. Home advantage, back every home team at Betfair close, 2% commission.
B6. Back every away team at Betfair close, 2% commission.
B7. Back every draw at Betfair close, 2% commission.
B8-B13. B5-B7 restricted to lower English leagues (E1-E3) and to top leagues (E0, SP1, D1, I1, F1, SC0):
    B8 home lower, B9 away lower, B10 draw lower, B11 home top, B12 away top, B13 draw top.
B14. Bet365 "2 Up" early-payout offer, lower bound: back the favourite at Bet365, lay at Betfair close
    (+1 tick, 5%); count as paid out only if 2 goals ahead at half time (a lower bound, because goals
    after half time also trigger it). Premier League only, where the offer runs.
