# Open loops (equity pod)

## Open
- Paper-track the bitcoin trend 5% sleeve monthly from Jan 2027 (rule in results_edges/PREREGISTRATION.md, A2). Confirm crypto ETN ISA eligibility.
- Investment-trust catalyst and UK merger-arb sleeves: need per-trust NAV and deal data (AIC, company RNS); not yet testable from here.
- Broker choice: Interactive Brokers recommended; Siddarth hasn't decided. Borrow cost is the deciding risk for the pod.
- Vol target cut to ~5% and real borrow: recommended, not decided.
- Arb-style sleeve (UK cash takeovers, investment-trust discount events): rule set written, not built or paper-tracked yet.
- Paper-tracking list from the edge search (see `equity-pod/research/Edge search for UK retail.md`); tracking would raise the trial count to 27.
- Data (`equity-pod/data/`, ~440 MB parquet/json) is not in git. It lives on Siddarth's Mac at ~/t212-research/pods/data. The Mac VM lacks pyarrow, so run the pod in a cloud container after staging data.
- Earlier research outside pods/ (~/t212-research: backtest.py, risk_analysis.py, capital_scaling, equity_outperformance, etc.) not yet reviewed or brought into this branch.

- Round 5 pre-registered options P1-P4 (EWMA vol targeting, momentum crash scaling, partial trading, no stops): test on forward paper incubation from Jan 2027.
- Start paper incubation: log targets and fills with runlog.py each rebalance, rebalance on a fixed day away from month-end, kill rules in runlog.KILL_RULES. Not started.
- Factor attribution against AQR factors (QMJ, BAB, HML-Devil, UMD) not yet run: AQR data library and jkpfactors.com not yet checked for reachability.
- Delisting returns missing (Yahoo survivors only) and SEC first-reported vs restated values not checked.

## Resolved
- 2026-12-21: Asset-class search Round 6 run: trend sleeve FAIL, bitcoin trend sleeve PASS (weak). See synthesis.
- 2026-12-21: Pod not viable -> shelved (Siddarth). Synthesis rewritten with the gap-check findings. Pod-specific loops (broker, vol target, P1-P4 incubation) are moot unless the pod is revived.
- 2026-12-21: Net share issuance near miss: failed on 2013-2020 data; dropped.
