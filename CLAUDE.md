# Betting pod branch (matched betting, paper only)

This branch is the betting pod. Its persistent memory ("brain") is `brain/`.

Before any work on this branch:
1. Read `brain/INDEX.md`, then the files it points to that bear on the task. Don't guess past decisions.
2. Code is in `betting-exchanges/paperbet/` (see `betting-exchanges/README.md`). The live paper agent's state is `betting-exchanges/agent_state/`: never overwrite it with a demo or test run.

Paper only. No real bets are ever placed.

At the end of every task, update the brain:
- `brain/facts.md`: raw facts and measured results, each with date and source.
- `brain/decisions.md`: Siddarth's decisions, quoted or exact, with date.
- `brain/open-loops.md`: unfinished work and questions; move resolved items to Resolved with the date.
- `brain/synthesis.md`: the current overall view. Rewrite it when the facts change it.
- `brain/log.md`: one line per task (for the paper agent: one line per run, with equity and cumulative P&L).

Rules: never store credentials, API keys or tokens anywhere in the brain (The Odds API key is a network secret, not a file). If a new finding conflicts with a brain entry, flag the conflict to Siddarth and ask before overwriting; until then, note both with dates.
