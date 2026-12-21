# Open loops (betting pod)

## Open
- Phase 2 for after 2027-01-21: options put to Siddarth on 21 Dec (lay football longshots at Smarkets on paper; Betfair BSP horse racing longshots, needs his download; or wind the pod down). Waiting for his pick.
- Chelsea v Aston Villa (21 Dec) qualifiers: results may lag in the results file; free bets follow once settled.
- mb_compare results not regenerated after the slippage fix; mb_compare cash-lock and price/odds mismatches with the agent unfixed.
- Laying longshots: best route to a proper test is Betfair BSP horse racing files (promo.betfair.com refused from the cloud; Siddarth would need to download them).
- The Odds API key returned INVALID_KEY earlier (likely "Bearer" prefix or bad paste); football-data.co.uk is used instead.

- Compare Smarkets vs Betfair agents' returns ledgers after a few weeks (started 21 Dec).

## Resolved
- 2026-12-21: "£100 cash is the binding limit": only in month 1. The monthly top-up year replay shows offer supply binds after that.
- 2026-12-21: Betting pod moved to `pod/betting`: the scheduled agent now runs and pushes here (old branch `claude/project-thread-4v1jtq` is an archive at 066dfc1), and PR 2 now targets `pod/betting` (still awaiting go-ahead to merge).
- 2026-12-21: Lay exchange: Smarkets 2% instead of Betfair 5% (PR 1 merged).
- 2026-12-21: Free bets tied up too much cash with £100 -> cash-split picker merged (PR 3).
