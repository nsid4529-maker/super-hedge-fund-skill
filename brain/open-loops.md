# Open loops (betting pod)

## Open
- Scheduled paper agent ("Paper matched-betting agent", Tue + Fri 7:23 PM UK) still runs from branch `claude/project-thread-4v1jtq` and commits agent_state there. This branch forked from it at commit 066dfc1 (run 2). Until the schedule is moved here, the live state on that branch is the source of truth; this branch's copy is a snapshot.
- PR 2 (3 bug fixes) is open against `claude/project-thread-4v1jtq`, awaiting Siddarth's go-ahead to merge. If the pod moves here, retarget it to `pod/betting`.
- Chelsea v Aston Villa (21 Dec) qualifiers: results may lag in the results file; free bets follow once settled.
- £100 cash is the binding limit; offers get skipped for cash.
- mb_compare results not regenerated after the slippage fix; mb_compare cash-lock and price/odds mismatches with the agent unfixed.
- Laying longshots: best route to a proper test is Betfair BSP horse racing files (promo.betfair.com refused from the cloud; Siddarth would need to download them).
- The Odds API key returned INVALID_KEY earlier (likely "Bearer" prefix or bad paste); football-data.co.uk is used instead.

## Resolved
- 2026-12-21: Lay exchange: Smarkets 2% instead of Betfair 5% (PR 1 merged).
