# Facts (equity pod)

Raw facts and measured results. Each item: date, fact, source. No interpretation here (that goes in synthesis.md).

## Setup and costs
- 2026-12 (pre-Dec 20): Siddarth is UK resident, retail scale. Current broker Trading 212 Invest/ISA: 0.15% FX fee, 0.5% UK stamp duty, no shorting except CFDs. Source: project notes.
- Trading 212 CFD shorts cost borrow + about 10%/yr markup; Interactive Brokers offers real stock borrow. Source: arbitrage pod assessment (Claude Doc, see sources.md).
- Cost comparison on £50k: Interactive Brokers about 1.1-2.0%/yr all in, vs Trading 212's currency fee alone about 1.1-1.8%/yr before CFD costs. Source: `equity-pod/research/Structural edges and near misses.md` (prices as of 20-21 Dec 2026).

## Pod design (frozen)
- Universe: S&P 500 members on each date. Signals: 12-month momentum (skip latest month), low volatility, value and quality from SEC filings (point in time, ranked within sector), equal weight. Squeeze protection: no short above 10% of float shorted, above 8 days to cover, or under half the shares free-floating. Source: `equity-pod/README.md`.
- Book rules: 10% vol target, 8% worst-month limit, 2x per side, halve at 12% drawdown, stop for good at 20%. Source: `equity-pod/book.py`.
- Overlay (built 20 Dec 2026): all capital in the S&P 500 with the pod on top; positions average 2.3x capital. "Dear borrowing" case = 3% over cash on longs, +2.5% on shorts (stand-in for a small CFD account). Source: `equity-pod/overlay.py`, `results_overlay/`.
- Known data gaps: 45 of 505 departed companies missing in Jan 2021; borrow fees (0.5%, 3% above 10% of float, 10% above 20%) are assumptions.

## Quant checks, 21 Dec 2026 (Feb 2021 - Nov 2026, monthly; source `equity-pod/results_quant/report.md`)
- Pod over cash: Sharpe 0.11, t 0.25 (0.36 autocorrelation-adjusted), deflated Sharpe 4% at 25 assumed trials. Alpha 0.3%/yr (t 0.12), beta 0.05.
- Overlay with dear borrowing: alpha -3.1%/yr (t -1.29), Sharpe vs S&P -0.34.
- Pod alone max drawdown 9.2%; the 12%/20% drawdown rules never fired.
- Trailing-24m vol forecast well calibrated (sd of z 0.94); EWMA worse. HMM regimes had no effect. Squeeze groups fail Bonferroni.

## Edge search, 21 Dec 2026 (source `equity-pod/research/Edge search for UK retail.md`, `PREREGISTRATION.md`)
- 20 pre-registered trials (6 equity/multi-asset, 14 betting); none passed. Pass = profit in both periods, held-out t>2, deflated Sharpe >90%.
- Residual momentum and 10-month trend timing failed.
- Net share issuance: alone Sharpe 1.04 then 0.28; added to pod, whole Sharpe 0.11 -> 0.35. Round 3 on new 2013-2020 data: Sharpe -0.01, and failed as a long-only tilt.
- Edge-search trial count: 26 (20 round 2 + 3 pre-registered round 3 + 3 post-hoc corrections).

## Structural / arb-style (source `equity-pod/research/Structural edges and near misses.md`)
- Small UK cash takeover deals: plausibly cash +2-5%/yr after stamp duty and occasional breaks; needs a disciplined rule set (written up in that file).
- Low-coupon gilts (0.375% 2030, 0.25% 2031) outside an ISA: about +£145-170/yr per £10k vs cash for a 40% taxpayer. Not a pod trade, a personal-tax one.

## Fundamentals gap checks, 21 Dec 2026 (source `equity-pod/results_gaps/`, `gap_report.py`)
- Monthly information coefficient, Feb 2021 - Nov 2026 (69 months): composite 0.008 (t 0.35); momentum 0.007, low vol -0.005, value 0.015, quality -0.004, issuance 0.037 (t 2.35, but failed on 2013-2020).
- IC needed just to pay 1.5%/yr costs at 10% vol, 20 independent bets a month, transfer coefficient 0.5: 0.019.
- Across the five pod versions (base, E3-E6): White's Reality Check p 0.09, Hansen SPA p 0.17, probability of backtest overfitting 9%.
- Pod monthly return autocorrelation -0.15 (se 0.12): no positive autocorrelation, so stop rules lack support (Kaminski and Lo 2014).
- Interactive Brokers $0.35 per-order minimum (tiered): trading cost 3.0%/yr at GBP 30k (Sharpe -0.27), 1.9% at 50k (-0.12), 1.0% at 100k (-0.01), vs 0.19%/yr in the old spread-only model.
- Data gates: 7 of 621 names flagged (4 one-day reversing jumps, 4 stale runs) in the 2017-2026 price table.
- Edge-search trial count: 27 (tennis longshot test T1 added 21 Dec, failed). Round 5 options P1-P4 pre-registered, not run.
- 2026-12-21 (equity-pod/asset_classes/round6.py, Yahoo monthly adj. closes to Nov 2026): benchmark 40 SPY/20 EFA/40 IEF held-out 2015-Nov 2026 Sharpe 0.584, max DD -21.2%. 12m trend sleeve on 10 ETFs (10% vol/asset, 0.75% fee) held-out 1.7%/yr, Sharpe -0.06, corr -0.22; 80/20 blend Sharpe 0.589, max DD -14.9%. Discovery 2004-14: sleeve Sharpe 0.59, 2008 +21%.
- 2026-12-21 (same script): BTC 10-month trend 5% sleeve, held-out 2021-Nov 2026: blend Sharpe 0.47 vs 0.33, max DD -20.2% vs -21.2%; 5% buy-and-hold 0.41, -23.2%; sleeve Sharpe 0.71, t 1.72. Discovery 2015-20: 1.30 vs 0.89.
- 2026-12-21 (subagent research, research_notes "Viable asset class for UK retail"): SG Trend Index 2000-Apr 2026 5.69%/yr, Sharpe 0.41, max DD -21% to -23%; DBMG/DBMF UCITS launched Mar 2025, 0.75%/yr. IBKR ISA has no futures. Crypto ETNs open to UK retail since 8 Oct 2025 (LSE).
- 2026-12-22 (equity-pod/asset_classes/btc_deep.py, Aug 2015-Nov 2026, USD): BTC 10m trend sleeve Sharpe 1.04, DD -61% vs buy-hold 0.96, -76%; in BTC 71% of months, 14 switches. 5% blend Sharpe 0.84 vs bench 0.57 (bootstrap p 0.002) vs 5% buy-hold blend 0.80 (trend vs buy-hold p 0.24, not proven). 11 of 22 lookback variants beat buy-hold. Same rule on ETH failed (sleeve Sharpe 0.35 vs ETH 0.65). Costs immaterial (3%/switch: 1.04 -> 0.99). Signal at Nov 2026 close: cash (59.5k < 10m avg 70.6k).
- 2026-12-22 (HMRC policy page; The Block 22 Apr 2026): crypto ETNs only Innovative Finance ISA-eligible from 6 Apr 2026 (existing S&S ISA holdings reclassified); Stratiphy approved IFISA manager with 21Shares ETNs. Pensions allowed since 8 Oct 2025. Cheapest LSE BTC ETNs: BTC1 0.05%, CBTC 0.10%, IB1T 0.15% (Finder, Sep 2026).
- 2026-12-22 (code review, equity-pod/asset_classes/REVIEW.md): fixed sparse ^IRX cash series and a dead daily-check block; results moved <= 0.01 Sharpe. With annual rebalancing (0.5% cost) trend and buy-hold 5% BTC blends both reach Sharpe 0.955 (DD -20.7% vs -23.5%); 0-3 day execution lag immaterial.
