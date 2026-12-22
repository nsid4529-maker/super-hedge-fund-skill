# Open loops (betting pod)

## Open
- 22 Dec fixtures.csv held only 10 matches (22-23 Dec); Boxing Day prices not yet published, so few picks. Friday run should have the holiday fixtures.
- Two-week copyable trial runs 22 Dec 2026 to 5 Jan 2027 (`--profile trial`). Review on 5 Jan: realised vs planned, offers that differed from their listed terms, picks that would have failed the worst-odds check.
- Fresher prices for copying: The Odds API network secret holds an invalid key; Siddarth would need to re-save the raw key. Until then, picks rely on the worst-odds limits.
- Trial offers marked "unverified" (token splits, Bet365 min odds/expiry, BetVictor markets): confirm on the bookmakers' sites.

- Compare Smarkets vs Betfair agents' returns ledgers after a few weeks (started 21 Dec).
- Operator protection ratings (not protected / medium / high) for each bookmaker not yet filled in RiskConfig.protection.

## Resolved
- 2026-12-22: Chelsea v Aston Villa qualifiers settled (Villa won); realised within 1p of locked-in; free bets placed.
- 2026-12-22: Phase 2 after 21 Jan: no longer needed. Matched betting continues while real offers last ("one fund for matched betting"), alongside a world-shares fund handled elsewhere. Outsider-laying and horse racing tests dropped.
- 2026-12-21: mb_compare re-run on fixed code (cash lock, UK bookmakers, qualifiers 2.0+, slippage, price filter); unneeded code deleted (simulator, arb strategies, Odds API scanner). The Odds API loop is closed: scanner removed.
- 2026-12-21: Risk checks wired into agent.py (check before each booked bet; data gate on each download). PR 8.
- 2026-12-21: PRs 2 (review fixes), 5 (year replay + bookmaker price filter) and 6 (one-month phase end 2027-01-21) merged into pod/betting at Siddarth's "merge the PRs".
- 2026-12-21: "£100 cash is the binding limit": only in month 1. The monthly top-up year replay shows offer supply binds after that.
- 2026-12-21: Betting pod moved to `pod/betting`: the scheduled agent now runs and pushes here (old branch `claude/project-thread-4v1jtq` is an archive at 066dfc1), and PR 2 now targets `pod/betting` (merged later the same day).
- 2026-12-21: Lay exchange: Smarkets 2% instead of Betfair 5% (PR 1 merged).
- 2026-12-21: Free bets tied up too much cash with £100 -> cash-split picker merged (PR 3).
