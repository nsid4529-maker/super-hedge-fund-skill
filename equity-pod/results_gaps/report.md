# Fundamentals-gap checks on the frozen pod

Period Feb 2021 - Nov 2026. Data gates: 7 of 621 names flagged ({'jump that reverses next day': 4, 'stale over 10 days': 4}).

## Signal strength (monthly information coefficient vs next month)

| Signal | Mean IC | t | Share of months > 0 | Gross IR (fundamental law, 20 bets, TC 0.5) | IC needed to pay 1.5% costs |
|---|---|---|---|---|---|
| momentum | 0.007 | 0.30 | 55% | 0.06 | 0.019 |
| low_vol | -0.005 | -0.15 | 52% | -0.03 | 0.019 |
| value | 0.015 | 0.78 | 52% | 0.12 | 0.019 |
| quality | -0.004 | -0.29 | 46% | -0.03 | 0.019 |
| issuance | 0.037 | 2.35 | 61% | 0.29 | 0.019 |
| composite (current pod) | 0.008 | 0.35 | 57% | 0.06 | 0.019 |

## Data snooping across the five pod versions
Best: E5 (t 1.55). Reality Check p = 0.09; SPA p = 0.17; probability of backtest overfitting = 9%.

## Stop rules
First-order autocorrelation of monthly pod returns -0.15 (se 0.12). Stops supported: False.

## Interactive Brokers per-order minimum

| Account | Sharpe | Trading cost a year |
|---|---|---|
| none | 0.11 | 0.19% |
| GBP 30,000 | -0.27 | 3.00% |
| GBP 50,000 | -0.12 | 1.88% |
| GBP 100,000 | -0.01 | 1.03% |
