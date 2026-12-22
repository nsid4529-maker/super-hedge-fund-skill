# Sid Arb Fund

The mother fund over every strategy in this repo. All of it is on paper: nothing here can place a bet or a trade.

- [FUND.md](FUND.md): the fund's combined equity, exposure and full strategy list.
- [fund.json](fund.json): the register. Add a strategy or change its status here.
- `fund.py`: rebuilds FUND.md from the pods' own ledgers.

```bash
python3 sid-arb-fund/fund.py
python3 -m pytest sid-arb-fund/tests
```

## How it fits together

Each pod keeps its own branch, code, state files and `brain/` notes. The fund only reads them, so a pod's scheduled
runs are unaffected. FUND.md is a snapshot: rerun `fund.py` after a pod run to refresh it.

| Branch | Holds |
|---|---|
| `pod/betting` | Matched-betting paper agents and betting research |
| `master` | Takeover arbitrage, in `arb-pod/` (PR 15) |
| `claude/project-thread-sxzhxu` | REIT, music royalty and AI compute research |
| `pod/equity-long-short` | Shelved equity and bond pods, bitcoin trend and other asset-class research |

A strategy is `live paper`, `approved`, `awaiting decision`, `in research`, `shelved` or `rejected`. A `live paper` strategy
needs a folder on its branch with a `returns.csv` (`ran_at`, `equity`, `open_exposure`) and a `state.json` (`bets`).
For the takeover arb, set `"format": "deals"` and point `path` at `arb-pod/state` when it goes live.

## Decisions

- 2026-12-22, Siddarth: "group all strategies under one mother fund (sid arb fund)". Read as a fund level above the
  existing pods. It revives no shelved strategy and sets no capital split between strategies.
- 2026-12-22, Siddarth: "start merging", in reply to merging this fund page and running the takeover arb weekly on
  paper from 22 January 2027.
