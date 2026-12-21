# Long/short bond and equity pods

Research only: no broker access. Monthly, in pounds, net of assumed costs.

- `book.py`: shared sizing, costs, limits (10% volatility target, 8% worst-month limit, 2x per side, halve at 12% drawdown, stop for good at 20%) and the optional discipline rules.
- `bond.py`: one US corporate bond per issuer, ranked on spread, value and six-month momentum. Interest-rate moves are removed with a duration-matched Treasury return. `like_for_like=True` ranks bonds only against bonds of similar risk; it was added after seeing the first results.
- `equity.py`: S&P 500 members on each date, ranked on 12-month momentum (skipping the latest month) and low volatility.

Discipline rules (written before they were run, not tuned): close a position at a 10% loss (bonds) or 20% (stocks) and bar it for 3 months; never add to a loser; a name down half its stop must re-qualify as new; no larger size after a losing month; cut to 75% at a 5% drawdown and 50% at 8%. Every closed position is in `results/positions_*.csv` with its reason and its rank when closed.

Known gaps: departed companies without free prices are missing from the equity pod (45 of 505 in January 2021). A bond with no month-end trade earns zero that month. Borrow fees (0.5% a year, 1.5% high yield) and the 0.5% financing margin are assumptions. Currency moves on profits are ignored. The bond file ends in November 2025.

Bond data: Open Source Bond Asset Pricing 2026, CC BY 4.0, https://openbondassetpricing.com/data/ (Dickerson, Robotti and Rossetti, 2026). Membership: github.com/fja05680/sp500 (MIT). Stock prices: Yahoo.

    python3 -B load_bonds.py
    python3 -B fetch_equity.py
    python3 -B run.py
    python3 -B -m unittest discover -s tests

## Second round: company accounts and squeeze protection (`run_equity.py`)

The bond pod is shelved. `fundamentals.py` adds value (earnings, cash flow and book value against market value) and quality (gross profit, income and cash-backed earnings against assets) from SEC filings, using only what had been filed by each date and ranking within sectors. All four signals count equally.

`squeeze.py` adds free float (the public float companies report each year) and FINRA short interest, used from 8 business days after each settlement date. Shorts are barred when over 10% of the float is already shorted, it would take over 8 days to cover, or under half the shares trade freely. Assumed borrow fees are 0.5%, 3% above 10% of float and 10% above 20%. These limits were set before the run. A few float figures look wrong where a company's filing and share count do not line up; they only lead to a stock not being shorted or costing more.

Results, including each step on its own, are in `results_fundamentals/`.

    python3 -B fundamentals.py
    python3 -B squeeze.py
    python3 -B run_equity.py

## Pod on top of an S&P 500 holding (`overlay.py`)

All the money sits in the S&P 500 and the final equity pod (value, quality, squeeze protection) is added on top, so total positions average 2.3 times capital. The pod earns no cash, pays its own costs and keeps its own loss limits. The 85% shares and 35% single-fund limits from the fund version cannot apply to a full index holding, and nothing cuts the index holding when markets fall. "Dear borrowing" charges 3% over cash on longs and 2.5% extra on shorts, as a rough stand-in for a small CFD account. Results are in `results_overlay/`.

    python3 -B overlay.py

## Quant checks (`quant.py`, `quant_report.py`)

Measures the frozen pod and overlay without changing a rule. `quant.py` holds the formulas (plain numpy, each tested against
qtmath, scikit-learn or statsmodels): Lo's autocorrelation-adjusted Sharpe t-stat, probabilistic and deflated Sharpe, minimum
track record, Newey-West regression, historical, normal and Cornish-Fisher VaR and expected shortfall, drawdowns, continuous
Kelly, Ledoit-Wolf shrinkage, principal components, EWMA and GARCH(1,1) volatility, a two-state hidden Markov model, and
square-root market impact. The report assumes 25 strategy versions were tried on this S&P 500 data. Results are in
`results_quant/`.

    python3 -B quant_report.py

## Fundamentals gap checks (`gap_report.py`, `diagnostics.py`, `dataqa.py`, `runlog.py`), 21 Dec 2026

Added after a review of what algorithmic trading books treat as fundamentals. Measurement only: the frozen pod is unchanged.

- `dataqa.py`: gates that stop a run on bad inputs (HTML saved as data, stale prices, one-day spikes that reverse, filings
  used before their filing date).
- `diagnostics.py`: information coefficient and the fundamental law (IR ~ TC x IC x sqrt(breadth)); White's Reality Check,
  Hansen's SPA and probability of backtest overfitting across all versions tried; factor attribution; a stop-rule check
  (Kaminski and Lo); Barroso and Santa-Clara momentum scaling; a capacity table.
- `runlog.py`: a manifest (commit, data hashes, config) beside each result; target and fill logging with implementation
  shortfall for paper incubation; pre-declared kill rules.
- `book.py` options (off by default): EWMA volatility targeting, partial trading toward the target, and Interactive Brokers'
  per-order minimum commission. Any non-default value is a pre-registered trial (results_edges/PREREGISTRATION.md, round 5).

Results (`results_gaps/`): the composite's monthly IC is 0.008 (t 0.35), well under the 0.019 needed just to pay 1.5% a
year of costs, so no sizing or construction change can make the current signals pay. Reality Check p 0.09 and SPA p 0.17
across the five versions tried. Pod returns are not positively autocorrelated, so stops have no theoretical support.
With Interactive Brokers' $0.35 minimum, trading costs rise to 3.0% a year at £30k (Sharpe -0.27), 1.9% at £50k and
1.0% at £100k.

    python3 -B gap_report.py
