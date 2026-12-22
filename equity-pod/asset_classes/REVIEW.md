# Code review: bitcoin trend sleeve backtest (22 Dec 2026)

Scripts: round6.py (pre-registered A1/A2), btc_deep.py (sensitivity), review_checks.py (review tests).
Data files are not in git: Yahoo chart JSON for SPY EFA EEM IEF TLT GLD DBC FXE UUP VNQ ^IRX BTC-USD ETH-USD GBPUSD=X,
plus d_BTC10.json (10y daily BTC) and irx_monthly_from_daily.csv (monthly mean of daily ^IRX).

| # | Finding | Severity | Status |
|---|---|---|---|
| 1 | Cash rate: Yahoo monthly ^IRX has only 45 real prints in the 136 months since Aug 2015; the rest were forward-filled (up to 1.5 points off in 2022). | Medium | Fixed: monthly mean of daily ^IRX. Results moved by at most 0.01 Sharpe. |
| 2 | btc_deep.py section 11 ("daily 200-day check") read a range=max daily request that Yahoo returns as monthly bars, so it computed nothing (Sharpe -4.1). Not used in the report. | Medium | Removed; daily check now in review_checks.py on 10y daily data. |
| 3 | Monthly rebalancing to 5% earns a rebalancing bonus from bitcoin's volatility and was not charged trading cost. | Medium | Tested with 0.5% rebalancing cost: monthly 0.83 (trend) vs 0.80 (buy-hold); quarterly 0.91 vs 0.88; annual 0.955 vs 0.955; never 0.81 (DD -39%) vs 0.67 (DD -65%). Conclusion unchanged: no Sharpe edge over buy-hold once rebalanced annually; drawdown cut remains. |
| 4 | Execution: signal at month-end close is traded at that same close. An LSE ETN trades later. | Low | Tested 0-3 day lag: CAGR 25-27%, Sharpe 0.67-0.69. Negligible. |
| 5 | Partial current month (21 Dec bar) is in the data. | Low | Harmless: all windows end Nov 2026; signal uses closed months only. |
| 6 | First entry into bitcoin (NaN -> 1) is not charged the 1% switch cost. | Low | One trade in 11 years; not fixed. |
| 7 | GBP view converts returns with GBPUSD but keeps the US T-bill as cash. | Low | Noted; no UK rate source reachable (BoE/FRED blocked). |
| 8 | Deflated Sharpe uses a null-hypothesis spread for trial Sharpes, not the measured spread across the 29 trials. | Low | Noted: treat DSR 95% as approximate. |

Checked and fine: signals use only data up to the prior month-end (shift(1)); switch costs charged in the month the position changes;
bootstrap is paired (same resampled months for both series) with geometric blocks of mean 6 months; windows match the pre-registration.
