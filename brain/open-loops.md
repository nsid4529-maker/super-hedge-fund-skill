# Open loops (equity pod)

## Open
- Broker choice: Interactive Brokers recommended; Siddarth hasn't decided. Borrow cost is the deciding risk for the pod.
- Vol target cut to ~5% and real borrow: recommended, not decided.
- Arb-style sleeve (UK cash takeovers, investment-trust discount events): rule set written, not built or paper-tracked yet.
- Paper-tracking list from the edge search (see `equity-pod/research/Edge search for UK retail.md`); tracking would raise the trial count to 27.
- Data (`equity-pod/data/`, ~440 MB parquet/json) is not in git. It lives on Siddarth's Mac at ~/t212-research/pods/data. The Mac VM lacks pyarrow, so run the pod in a cloud container after staging data.
- Earlier research outside pods/ (~/t212-research: backtest.py, risk_analysis.py, capital_scaling, equity_outperformance, etc.) not yet reviewed or brought into this branch.

## Resolved
- 2026-12-21: Net share issuance near miss: failed on 2013-2020 data; dropped.
