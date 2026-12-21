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

## Round 2 (written 21 Dec 2026, after round 1 results, before running these). Trials so far: 20.
The aim is to give the two near misses a fair chance on data never used before, not to tweak them.
New trials: 4, so the running total is 24 and deflated Sharpe uses 24.

E5b. Net share issuance alone, exactly as E5, on NEW earlier data: Jan 2011 - Dec 2020 (prices and SEC
     filings before the original sample). Pass: positive, t > 2, deflated Sharpe > 90% on this new period alone.
E7.  Long-only tilt, no shorting costs: hold the S&P 500 and add the E5 long leg minus an equal amount of the
     index (i.e. top-fifth low-issuance stocks vs SPY), 0.1% per trade. Same new period, then 2021-Nov 2026.
B2b. Lay sub-10% longshots, football, on NEW seasons 2012/13 - 2023/24 (never used), all leagues on
     football-data.co.uk main files. No Betfair prices then, so the lay price is Pinnacle's closing price
     + 1 Betfair tick, 2% commission. Selection uses Pinnacle's closing margin-free probability < 10%.
B15. Selective 2 Up (lower bound) dropped: snapshot prices give about 1 cheap qualifier a season, too few to test.
Blocked: Betfair horse-racing starting-price files (site refused automated download), so no racing test.

## Round 3 results (21 Dec 2026)
- E5b (net issuance alone, new data). Deviation: SEC XBRL share counts start in 2010, and the pod needs 24 warm-up months, so the tested window is Jan 2013 - Dec 2020 (96 months), not Jan 2011. Universe: S&P 500 members with free Yahoo prices (delisted names missing, so survivors only) and an SEC name match (about 88%). Result: Sharpe -0.01, t -0.03, deflated Sharpe 2%. FAIL.
- E7 (long-only tilt, top fifth low issuance minus SPY, 0.1% per trade). 2013-2020: +0.1% a year, t 0.05. 2021-Nov 2026: +3.6% a year, t 0.78 (2021-22 +11.3%, 2023-26 -0.2%). FAIL.
- B2b (lay sub-10% longshots, 12 unused football seasons, 22 leagues, 6,382 bets). As written: +22.3% per GBP 1, t 5.45, all 12 seasons positive, BUT the construction is flawed: laying at Pinnacle's back price (which still contains Pinnacle's margin) hands the layer that margin. Not counted as a pass.
- Post-hoc corrections (chosen after seeing the result, so flagged, 3 extra trials): lay at margin-free fair odds + 1 tick, 2% commission. Shin +9.2% t 1.86 (6/12 seasons); power +6.6% t 1.30 (6/12); multiplicative +17.0% t 3.88 (9/12). None is a clean pass.
- Mechanism check: the longshots won 5.59% of the time against 6.4-7.4% implied by every margin-removal method.
- Trial count for the edge search: 20 (round 2) + 3 (round 3) + 3 post-hoc = 26.

## Round 4 (written 21 Dec 2026, before downloading any tennis data)
T1. Lay tennis longshots. Data: tennis-data.co.uk ATP and WTA main files, 2012-2025. Pinnacle closing odds (PSW/PSL).
    Completed matches only (retirements and walkovers treated as void). Selection: player whose Shin margin-free
    probability is under 10%. Lay at Shin fair odds + 1 Betfair tick, 2% commission, GBP 1 backer stake.
    Discovery 2012-2018, held out 2019-2025. Pass: profit in both, held-out t > 2, deflated Sharpe > 90% at 27 trials.
    Power and multiplicative fair odds are reported as sensitivity only, not as extra chances to pass.
- T1 result (21 Dec 2026). Data available: ATP only, 2012-2020, 2022, 2023, 2025 (2021, 2024 and all WTA files not downloaded). 2,201 longshots.
  Won 5.41% vs Shin-implied 6.04%, power 5.37%, multiplicative 7.05%. Shin lay: 2012-18 -21.7% per GBP 1 (t -1.54, 2/7 years up);
  2019-25 +37.6% (t 2.87, DSR 73%). FAIL (loses in discovery). Power version also loses in discovery. In tennis the power method already
  prices longshots correctly, so there is no bias left to lay. Edge-search trial count: 27.

## Round 5: options from the fundamentals gap analysis (written 21 Dec 2026, NOT yet run)
Code exists for each (book.CONFIG options, diagnostics.momentum_scale); the defaults reproduce the frozen pod, so nothing
changes until an option passes. Each counts as one trial (edge-search count would go from 27 to 31).
P1. Volatility targeting with EWMA (half-life 2 months) instead of the trailing 24-month estimate. Expected effect: smaller
    left tail, not a higher Sharpe (Harvey et al. 2018; Cederburg et al. 2020).
P2. Momentum crash protection: scale the momentum signal's weight in the composite by 12% / its 6-month realised volatility,
    capped at 2 (Barroso and Santa-Clara 2015).
P3. Partial trading: move half-way to the target each month (trade_fraction 0.5; Garleanu and Pedersen 2013).
P4. No stop rules (circuit breaker and hard stop off): the pod's monthly returns show no positive autocorrelation
    (AR1 -0.15, se 0.12), so Kaminski and Lo give no reason for stops to add value.
Test data: forward paper incubation from Jan 2027 (frozen code, logged targets and fills via runlog.py), at least 24 months,
against the frozen pod on the same months. Pass: better than the frozen pod with Reality Check / SPA p < 0.10 across all
versions tried. Live-only practice (not a trial): rebalance on a fixed day away from month-end, using closing-auction orders.
## Round 6: asset classes beyond equities (written 21 Dec 2026, after downloading Yahoo monthly prices, before computing any result)
Context: the equity pod is shelved (Siddarth, 21 Dec: "for the equity pod dump it if it is not viable - switch to another asset").
Benchmark: a plain 60/40 in USD total returns: 40% SPY, 20% EFA, 40% IEF, rebalanced monthly. Excess returns over 3-month T-bills (^IRX).
Data: Yahoo monthly adjusted closes (dividends in). ETFs: SPY EFA EEM IEF TLT GLD DBC FXE UUP VNQ (each joins once it has 36 months of history). BTC-USD.

A1. Trend-following sleeve (proxy for the iMGP DBi Managed Futures UCITS ETF, DBMG/DBMF on LSE, 0.75%/yr).
    Signal: sign of each asset's trailing 12-month return in excess of T-bills. Size: 10%/yr target vol per asset using
    trailing 36-month vol, divided by the number of live assets. Sleeve return = T-bill + sum(w * excess return)
    - 0.75%/yr fee - 0.10% per unit of turnover. Blend = 80% benchmark + 20% sleeve, rebalanced monthly.
    Discovery Jan 2004 - Dec 2014; held out Jan 2015 - Nov 2026. No parameters are tuned (12m / 36m / 10% fixed from the literature).
    Pass (held-out): blend Sharpe > benchmark Sharpe AND blend max drawdown smaller than benchmark's AND sleeve excess return > 0.
    Discovery must not contradict (blend Sharpe >= benchmark).
A2. Bitcoin trend, 5% sleeve: hold BTC when month-end price > 10-month average, else T-bills. 1% per switch, 0.25%/yr ETN fee.
    Blend = 95% benchmark + 5% sleeve. Discovery Aug 2015 - Dec 2020; held out Jan 2021 - Nov 2026.
    Pass: blend Sharpe > benchmark Sharpe in both periods AND held-out blend max drawdown no worse than benchmark's + 1 point.
    5% buy-and-hold BTC reported for comparison only.
New trials: 2, running total 29.
- Round 6 results (21 Dec 2026, script round6.py, Yahoo monthly data to Nov 2026):
  A1 trend sleeve. Discovery 2004-14: benchmark Sharpe 0.64, max DD -31%; blend 0.75, -22%; sleeve Sharpe 0.59 (2008 +21%).
     Held out 2015-Nov 2026: benchmark Sharpe 0.584, max DD -21.2%; blend 0.589, -14.9%; sleeve 1.7%/yr, Sharpe -0.06 (excess < 0),
     correlation -0.22, 2022 +9.6%. FAIL (sleeve excess return negative after 0.75% fee). It cut drawdowns but did not pay.
  A2 bitcoin trend 5% sleeve. Discovery 2015-20: benchmark 0.89 -> blend 1.30. Held out 2021-Nov 2026: benchmark Sharpe 0.33,
     max DD -21.2%; blend 0.47, -20.2% (5% buy-and-hold: 0.41, -23.2%). Sleeve Sharpe 0.71, t 1.72. PASS on the written rule,
     but weak: 71 months, one asset, t < 2, and the gain comes from bitcoin's own return. Paper-track before real money.
  Trial count: 29.
