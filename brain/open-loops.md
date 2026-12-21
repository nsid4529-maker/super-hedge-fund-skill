# Open loops (betting pod)

## Open
- Phase 2 for after 2027-01-21: Siddarth asked to simulate options 1 and 2 (21 Dec). Option 1 (lay football outsiders) done: small edge, t 1.90, not proven. Option 2 (horse racing outsiders on Betfair BSP) waits for Siddarth to download the daily files to ~/betfair-bsp (Terminal command given in the thread). Then compare and he picks.
- Chelsea v Aston Villa (21 Dec) qualifiers: results may lag in the results file; free bets follow once settled.
- Free-bet odds: the fixed mb_compare says free bets at odds 2-4 earn about twice the baseline with £100 over 8 weeks. The live agent uses 2.0-10.0 with the cash split; narrowing it to 2.0-4.0 is a question for Siddarth.

- Compare Smarkets vs Betfair agents' returns ledgers after a few weeks (started 21 Dec).
- Operator protection ratings (not protected / medium / high) for each bookmaker not yet filled in RiskConfig.protection.

## Resolved
- 2026-12-21: mb_compare re-run on fixed code (cash lock, UK bookmakers, qualifiers 2.0+, slippage, price filter); unneeded code deleted (simulator, arb strategies, Odds API scanner). The Odds API loop is closed: scanner removed.
- 2026-12-21: Risk checks wired into agent.py (check before each booked bet; data gate on each download). PR 8.
- 2026-12-21: PRs 2 (review fixes), 5 (year replay + bookmaker price filter) and 6 (one-month phase end 2027-01-21) merged into pod/betting at Siddarth's "merge the PRs".
- 2026-12-21: "£100 cash is the binding limit": only in month 1. The monthly top-up year replay shows offer supply binds after that.
- 2026-12-21: Betting pod moved to `pod/betting`: the scheduled agent now runs and pushes here (old branch `claude/project-thread-4v1jtq` is an archive at 066dfc1), and PR 2 now targets `pod/betting` (merged later the same day).
- 2026-12-21: Lay exchange: Smarkets 2% instead of Betfair 5% (PR 1 merged).
- 2026-12-21: Free bets tied up too much cash with £100 -> cash-split picker merged (PR 3).
