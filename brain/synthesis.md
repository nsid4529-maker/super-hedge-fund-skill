# Synthesis (equity pod), as of 21 Dec 2026 (rewritten after the fundamentals gap checks; Siddarth approved replacing outdated findings)

**The long/short equity pod is shelved: it is not viable.** Siddarth decided on 21 Dec 2026 to dump it and switch to another asset class.

Why:
- The signals are too weak to pay costs. The composite's monthly information coefficient over Feb 2021 - Nov 2026 is 0.008 (t 0.35). Just covering 1.5% a year of costs needs 0.019, so no change to sizing or portfolio construction can rescue it.
- The measured Sharpe of 0.11 over cash is indistinguishable from luck: deflated Sharpe 4%, Reality Check p 0.09 and SPA p 0.17 across the versions tried.
- Real costs are higher than the original model. With Interactive Brokers' $0.35 per-order minimum, trading costs are 3.0% a year at GBP 30k, 1.9% at 50k and 1.0% at 100k, against 0.19% in the spread-only model. That gives a negative Sharpe at every likely account size. CFD-style borrowing (Trading 212) is worse still: about -3% a year against the S&P 500.
- The search for a new signal found nothing. 27 pre-registered trials failed, and the one near miss (net share issuance) collapsed on 2013-2020 data.
- Risk control was never the problem. Volatility forecasts were well calibrated. The stop rules never fired and have no statistical support, since returns are not positively autocorrelated.

What stays useful: the research tooling (quant.py, diagnostics.py, dataqa.py, runlog.py) and the discipline of pre-registration, held-out data and trial counting. These carry over to the next asset class. Event-driven trades (UK cash takeovers, investment-trust discount events) and low-coupon gilts remain candidates outside a factor pod.

## Replacement asset class (21 Dec 2026, Round 6 of the pre-registered search; trial count 29)
- Default: a plain global equity + bond UCITS mix in an ISA/SIPP at Trading 212 (no commission, 0.15% FX fee). Everything else must improve it.
- Trend-following sleeve (proxy for iMGP DBi Managed Futures UCITS ETF, DBMG on LSE, 0.75%/yr): FAILED. 2015-Nov 2026 it cut the 60/40's
  max drawdown from -21% to -15% at 20% weight, but earned less than T-bills after the fee (Sharpe -0.06), so the blend's Sharpe barely moved
  (0.584 -> 0.589). It is crash insurance (2008 +21%, 2022 +10%), not an edge. Optional, not recommended as a return source.
- Bitcoin trend, 5% sleeve (hold BTC when above its 10-month average, else cash; via an LSE-listed crypto ETN): PASSED the written rule in
  both periods (held-out blend Sharpe 0.33 -> 0.47, max DD -21.2% -> -20.2%), but evidence is weak (71 held-out months, t 1.7, one asset).
  Deep analysis (22 Dec): the gain comes from holding a small bitcoin slice; the trend filter's extra over buy-and-hold is not proven
  (p 0.24) and the rule failed on ether. Its reliable effect is cutting drawdowns (-61% vs -76%; 2022 +1% vs -64%). Treat as an optional
  small bitcoin holding with a loss limiter, not an edge. Paper-track at 2.5-5% from Jan 2027. No stocks-and-shares ISA route since 6 Apr 2026.
- Not pursued: carry and volatility selling (crash-prone, no UCITS access); merger arb and investment-trust catalysts need NAV/deal data not reachable yet.
