# Pre-registered tests: listed property (written 22 Dec 2026, before computing any result)

Seen beforehand: only which Yahoo price series exist and their start dates. Trials so far in the project: 29.
New trials: 3, running total 32. No parameter is tuned; the 10-month average is the one used in earlier rounds.

Data: Yahoo monthly adjusted closes (dividends included), complete months to Nov 2026. Signals use month-end
data and are applied to the next month. Cash earns the 3-month US T-bill (^IRX) for US tests. For the UK test,
cash earns Bank of England Bank Rate if it can be fetched, otherwise ^IRX, and the choice is stated.

R1. REIT sleeve. Benchmark 60/40 as in round 6 (40% SPY, 20% EFA, 40% IEF, monthly). Blend = 90% benchmark
    + 10% VNQ, less 0.10% per unit of turnover on the sleeve at each rebalance (approximated as 0.02%/yr).
    Discovery Nov 2004 - Dec 2014, held out Jan 2015 - Nov 2026.
    Pass: blend Sharpe > benchmark Sharpe in both periods AND held-out max drawdown no worse than benchmark's + 1 point.
R2. UK property trend timing. Hold IUKP.L (iShares UK Property ETF) when its month-end total-return price is above
    its 10-month average, otherwise cash. Cost 0.20% per switch (ETF, no stamp duty).
    Discovery Nov 2009 - Dec 2017, held out Jan 2018 - Nov 2026.
    Pass: excess return over cash positive in both periods, held-out t > 2, deflated Sharpe > 90% at 32 trials.
R3. Rate-signal REITs. Hold VNQ when the US 10-year yield (^TNX) is below its 10-month average, otherwise cash.
    Cost 0.10% per switch. Periods as R1. Pass: as R2.

Buy and hold is reported beside R2 and R3 for comparison. Not trials, description only: data-centre REITs (DLR,
EQIX), listed music companies (UMG, WMG, RSVR), UK REIT discounts to net asset value today, and the December H100
market on Polymarket against the published index. Data-centre REITs are picked with hindsight, so their
past return is not evidence.
