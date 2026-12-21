# Synthesis (equity pod), as of 21 Dec 2026 (rewritten after the fundamentals gap checks; Siddarth approved replacing outdated findings)

**The long/short equity pod is shelved: it is not viable.** Siddarth decided on 21 Dec 2026 to dump it and switch to another asset class.

Why:
- The signals are too weak to pay costs. The composite's monthly information coefficient over Feb 2021 - Nov 2026 is 0.008 (t 0.35). Just covering 1.5% a year of costs needs 0.019, so no change to sizing or portfolio construction can rescue it.
- The measured Sharpe of 0.11 over cash is indistinguishable from luck: deflated Sharpe 4%, Reality Check p 0.09 and SPA p 0.17 across the versions tried.
- Real costs are higher than the original model. With Interactive Brokers' $0.35 per-order minimum, trading costs are 3.0% a year at GBP 30k, 1.9% at 50k and 1.0% at 100k, against 0.19% in the spread-only model. That gives a negative Sharpe at every likely account size. CFD-style borrowing (Trading 212) is worse still: about -3% a year against the S&P 500.
- The search for a new signal found nothing. 27 pre-registered trials failed, and the one near miss (net share issuance) collapsed on 2013-2020 data.
- Risk control was never the problem. Volatility forecasts were well calibrated. The stop rules never fired and have no statistical support, since returns are not positively autocorrelated.

What stays useful: the research tooling (quant.py, diagnostics.py, dataqa.py, runlog.py) and the discipline of pre-registration, held-out data and trial counting. These carry over to the next asset class. Event-driven trades (UK cash takeovers, investment-trust discount events) and low-coupon gilts remain candidates outside a factor pod.
