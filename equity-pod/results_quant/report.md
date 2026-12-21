# Quant checks on the equity pod and the S&P 500 overlay

Monthly, Feb 2021 to Nov 2026. Strategy versions assumed tried on this data: 25.

## 1. Is the edge real?

| Series | Sharpe | t | t, autocorrelation-adjusted | Prob. true Sharpe > 0 | Deflated, 10 / 25 / 50 trials | Years needed (1 trial / after trials) |
|---|---|---|---|---|---|---|
| pod over cash = overlay minus S&P 500, base costs | 0.11 | 0.25 | 0.36 | 60% | 10% / 4% / 2% | 251.7 / n/a |
| overlay minus S&P 500, dear borrowing | -0.34 | -0.81 | -1.15 | 20% | 1% / 0% / 0% | n/a / n/a |
| S&P 500 over cash (not a tried strategy) | 0.90 | 2.18 | 2.55 | 98% | n/a / n/a / n/a | 3.6 / 3.6 |

With 25 tries at a 5% test, the chance that at least one looks significant by luck alone is 72%.

## 2. Alpha and beta against the S&P 500 (Newey-West t-stats)

| Series | Alpha a year | t | Beta | R² |
|---|---|---|---|---|
| pod alone | 0.3% | 0.12 | 0.05 | 0.01 |
| overlay, base costs | 0.3% | 0.12 | 1.05 | 0.75 |
| overlay, dear borrowing | -3.1% | -1.29 | 1.04 | 0.75 |

## 3. Tail risk, one month at 95%

| Series | VaR hist | ES hist | VaR normal | VaR Cornish-Fisher | Max drawdown | Longest months under water | Worst month |
|---|---|---|---|---|---|---|---|
| overlay, base costs | 7.0% | 8.0% | 5.9% | 6.3% | -15.3% | 11 | -8.6% |
| overlay, dear borrowing | 7.3% | 8.3% | 6.2% | 6.6% | -16.1% | 24 | -8.8% |
| S&P 500 | 4.5% | 6.1% | 4.7% | 5.0% | -14.4% | 17 | -8.0% |
| pod alone | 2.4% | 4.8% | 3.2% | 3.7% | -9.2% | 13 | -9.2% |

## 4. Leverage (continuous Kelly)

| Series | Kelly | Half Kelly | Kelly if the mean is one standard error lower | Log growth a year at 1x | at Kelly |
|---|---|---|---|---|---|
| S&P 500 | 7.2x | 3.6x | 3.9x | 13.8% | 44.1% |
| overlay, base costs | 5.3x | 2.7x | 2.6x | 14.2% | 35.5% |
| overlay, dear borrowing | 3.9x | 1.9x | 1.1x | 10.9% | 20.2% |

## 5. Book risk (unit-size book, before the pod scales it)

- Names held: 237. Ledoit-Wolf shrinkage intensity: 0.08.
- Ex-ante volatility a year: 8.2% from the sample covariance, 8.0% after shrinkage.
- The first principal component (the market) carries 30% of the stocks' variance but 3% of the book's.
- Condition number: effectively infinite (the sample matrix is singular) for the sample covariance, 1,304 after shrinkage, so only the shrunk matrix can be inverted for optimisation.

Volatility forecasts against the next month (sd of z near 1 is unbiased; lower QLIKE is better):

| Forecast | Months | sd of z | Share beyond 2 sd | QLIKE |
|---|---|---|---|---|
| trailing 24 months (what the pod sizes with) | 69 | 0.94 | 3% | -6.458 |
| sample covariance, 252 days | 70 | 1.04 | 4% | -6.493 |
| Ledoit-Wolf covariance, 252 days | 70 | 1.07 | 6% | -6.478 |
| EWMA daily, lambda 0.94 | 70 | 1.12 | 7% | -6.398 |

GARCH(1,1) on the book's daily returns: alpha 0.046, beta 0.939, so a volatility shock halves in about 46 trading days.

## 6. Regimes (two-state hidden Markov model on daily S&P 500 returns)

- Calm state: 10% volatility a year; rough state: 30%. Chance of staying calm each day 98.2%, rough 95.6%.
- Pod excess return a year in months that started calm: 1.6% (46 months); started rough: -0.7% (24 months). t of the difference: 0.30.
- The model is fitted on the whole history, so this is a description, not a trading signal.

## 7. Squeeze study after a multiple-testing correction

7 groups were compared, so Bonferroni needs |t| above 2.69. Groups passing: none.
