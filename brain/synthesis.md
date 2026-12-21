# Synthesis (equity pod), as of 21 Dec 2026

The pod has no proven edge. Over Feb 2021 - Nov 2026 it earned a Sharpe of 0.11 over cash with almost no market beta, which after 25 assumed strategy tries is indistinguishable from luck (deflated Sharpe 4%). Risk control works: volatility forecasts are well calibrated and the drawdown rules never had to fire.

Costs decide whether it is worth running. With cheap real borrow the pod roughly breaks even; with CFD-style dear borrowing (Trading 212) the overlay loses about 3% a year against the S&P 500. So the broker matters more than any signal tweak, which is why Interactive Brokers is recommended.

The search for a new signal has not found one: 20 pre-registered trials failed and the one near miss (net share issuance) collapsed on fresh data. The most promising additions are event-driven rather than factor signals: agreed UK cash takeovers and investment-trust discount events, which earn a spread for bearing deal risk rather than relying on a backtested anomaly.

Next useful step: decide the broker, then paper-track the arb-style sleeve with a frozen rule set before adding anything else.

Update 21 Dec 2026 (fundamentals gap checks; earlier text kept above until Siddarth confirms): the pod's signals are too weak to pay costs at all. The composite's monthly information coefficient is 0.008, under half the 0.019 needed just to cover 1.5% a year of costs, so no change to sizing or portfolio construction can rescue it. Once Interactive Brokers' per-order minimum is modelled, costs are 1-3% a year below £100k, which turns the "roughly breaks even with cheap borrow" view above into a loss at Siddarth's likely account size. The drawdown and stop rules have no statistical reason to help, since returns are not positively autocorrelated. The pod is worth keeping only as a frozen paper incubation with logged targets and fills, while capital goes to an index fund plus the arb-style sleeve.
