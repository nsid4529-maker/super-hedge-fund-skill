# Log (betting pod)

## Paper agent runs
- Run 1, 2026-12-20: 2 qualifiers placed (Chelsea v Villa), equity £100, exposure £60.49.
- Run 2, 2026-12-21: 1 qualifier (Betfred), equity £100, exposure £80.98, cumulative P&L £0.

## Tasks
- 2026-12-21: Branch `pod/betting` created from `claude/project-thread-4v1jtq` at 066dfc1. Brain seeded from project notes, results and agent state.
- 2026-12-21: Scheduled agent moved to `pod/betting` and set to daily; PR 2 retargeted here.
- 2026-12-21: Free-bet picker made cash-aware (shares free cash across waiting free bets); PR into `pod/betting`.
- 2026-12-21: Per-strategy replay of last week (6 variants, £100 each); see facts.md.
- 2026-12-21: PR 3 merged. Added parallel Betfair 5% agent; Betfair run 1: 2 qualifiers (Chelsea v Villa), equity £100, exposure £60.49.
- 2026-12-21: 12-month replay (both agents) + bookmaker-price sanity filter; see facts.md.
- 2026-12-21: monthly £100 top-up replay (year): adds ~£20/yr profit; offer supply, not cash, is the binding limit after month 2.
