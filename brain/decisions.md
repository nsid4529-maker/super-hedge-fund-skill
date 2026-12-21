# Decisions (equity pod)

Exact decisions by Siddarth, with dates. Recommendations that he has not yet accepted are marked "recommended, not decided".

- 2026-12 (Dec 20-21): Fund focus is the long/short equity pod only. Bond pod shelved (costs ate returns). Separate arbitrage pod rejected; arb-style trades go inside this pod instead.
- 2026-12-21: Siddarth open to brokers beyond Trading 212.
- 2026-12-21: "create two branches for each pod - make sure each has its own brain" -> this branch (`pod/equity-long-short`) with `brain/`.
- 2026-12-21: Memory rules (apply to this brain): read memory before acting; keep facts, decisions, open loops and synthesis separate and indexed; save exact decisions, constraints and sources; never store secrets; update at the end of each task; flag conflicts and ask before overwriting.

- 2026-12-21: "yes replacing all outdated findings with new information. merge the PRs. for the equity pod dump it if it is not viable - switch to another asset. DO not limit to just trading 212 - any eu available platform works" -> pod shelved as not viable; outdated synthesis replaced; search for another asset class on any UK/EU-available platform.

## Constraints
- Research and paper only. No broker access from code.
- Freeze pod rules: measure without changing a rule (quant checks were run this way).
- Any new signal must be pre-registered and counted toward the trial count before it is run.

## Recommended, not decided
- Arb-style trades in the pod: merger arb on agreed cash takeovers; UK investment-trust discount events (tenders, wind-downs). Share-for-share merger arb only with real shorts. Rejected: pairs/stat arb, index add/delete.
- Drop net share issuance (failed out of sample). (Pod now shelved, so earlier pod recommendations on broker and vol target are moot.)
