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
