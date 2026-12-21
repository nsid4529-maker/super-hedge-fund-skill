# Equity pod branch (long/short equity)

This branch is the long/short equity pod. Its persistent memory ("brain") is `brain/`.

Before any work on this branch:
1. Read `brain/INDEX.md`, then the files it points to that bear on the task. Don't guess past decisions.
2. Code and results live in `equity-pod/` (see `equity-pod/README.md`). Price and filing data are not in git; rebuild them with the fetch scripts.

At the end of every task, update the brain:
- `brain/facts.md`: raw facts and measured results, each with date and source.
- `brain/decisions.md`: Siddarth's decisions, quoted or exact, with date.
- `brain/open-loops.md`: unfinished work and questions; move resolved items to the Resolved section with the date.
- `brain/synthesis.md`: the current overall view. Rewrite it when the facts change it.
- `brain/log.md`: one line per task.

Rules: never store credentials, API keys or tokens anywhere in the brain. If a new finding conflicts with a brain entry, flag the conflict to Siddarth and ask before overwriting; until then, note both with dates.
