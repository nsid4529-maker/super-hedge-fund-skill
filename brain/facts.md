# Facts (betting pod)

Raw facts and measured results. Each item: date, fact, source. Interpretation goes in synthesis.md.

## Exchanges and costs (Dec 2026, source `betting-exchanges/RESEARCH.md`)
- Betfair: 5% commission + Expert Fee (20% of gross profit over £25k in 52 weeks, 40% over £100k). Live API key £299 one-off; delayed key free (1-180 s delay). Needs login + app key.
- Smarkets, Betdaq, Matchbook: 2% commission. Betdaq API £250 one-off.
- Smarkets API blocks cloud IPs (Cloudflare) and is blocked in Claude's built-in browser. Betfair site blocked for Claude's browser too.
- 2026-12-21: Betfair BSP files (promo.betfair.com/betfairsp/prices/dwbfpricesukwinDDMMYYYY.csv) give 403 from the cloud. On Siddarth's Mac, curl with redirects + cookies got one valid file (102 rows; file named 1 Dec holds races of 30 Nov, so use event_dt), but Claude is told not to access the site, so Siddarth must download them himself.

## Results on real odds (football-data.co.uk)
- 2026-12-20: bookie-vs-Betfair arbs are close to nonexistent. Matched betting works: a £10 qualifier costs ~62p; a £10 free bet locks ~£6.86 at 5% commission.
- 2026-12-20: Synthetic 8-week sim with £100: ~£358, mostly matched betting (~60% one-off sign-ups), arbs ~£20; £100 cash is the binding constraint. Assumption-driven.
- 2026-12-21: Quant study, 14,618 matches (`results/study/report.md`): power/Shin de-vig best; longshot bias real but unprofitable at Betfair; value betting vs Pinnacle had +1.1% CLV but lost money and fails deflated Sharpe. 2026/27 files have no Pinnacle columns.
- 2026-12-21: Laying sub-10% football longshots, 12 unused seasons, 6,382 bets: longshots win 5.6% vs 6.4-7.4% implied. At Shin-fair odds +1 tick (no exchange prices in those seasons), 2% commission: +9.2% per £1 of lay stake, t 1.86. Not proven (~7,400 bets needed). See "Phase 2 option 1" below for the test on real Betfair closing prices, which is the one to quote.
- 2026-12-21: Tennis test T1 (ATP 2012-25): FAILED. Longshots win 5.4% = power-implied 5.4%.
- 2026-12-21: Bet365 "2 Up" offer worth it only ~1x per season.
- 2026-12-21 (re-run on fixed code, replaces the earlier mb_compare entry): `mb_compare.py`, 10 matched betting strategies, 500 runs, real closing odds, nine leagues 2024/25-2026/27, 35 assumed UK bookies (`results/mb_compare/`). Books like the agent (matches 1-4 days ahead, cash tied up until the day after the match), UK bookmakers only, qualifiers 2.0+, slippage drawn after the pick, same bad-price filter as the agent. £100 / 8 wk: baseline (Betfair, free bets 3-10) median £288, ~6 free bets expire for lack of cash; free bets at odds 2-4 £606 (beats baseline in 100% of paired runs); Smarkets +£27 (71%); free bets 6-15 £92; biggest-first £169. £100 / 6 mo: free bets 2-4 £1,081, Smarkets £1,052, baseline £971. £250 / 8 wk: Smarkets £703, free bets 2-4 £697, baseline £671. £250 / 6 mo: Smarkets £1,252 (+£87, 97%). Sign-ups only ~£500-600. Reloads assumption-heavy.

## Paper agent (`paperbet/agent.py`)
- Paper matched betting on real fixtures.csv prices, £100 start, state in `betting-exchanges/agent_state/` (state.json, bets.csv, returns.csv, REPORT.md).
- Schedule: scheduled task "Paper matched-betting agent", daily 7:23 PM UK (since 21 Dec 2026), runs on branch `pod/betting`. football-data.co.uk publishes fixtures.csv ~Tue/Fri, so most days only settle bets.
- Bookmakers priced in 2026/27 data: Bet365, Bwin, Betfred, BetVictor, Paddy Power, Sky Bet (not William Hill or Betfair Sportsbook).
- Demo replay 6 Nov - 15 Dec 2026: £100 -> £182.69 (sign-up free bets +£75).
- Offers and account restrictions (gubbing) are assumptions, not data.

## Code review, 21 Dec 2026 (PR 1 merged)
- Core formulas OK. Bugs: `agent demo` overwrote live state unless --state-dir; mb_compare slippage drawn per candidate (mostly dodged) and RNG desync in paired runs; `strategies._best_lay` ranked by lay minus commission (picked Betfair over better Smarkets). Fixes 1-3 in PR 2 (merged into pod/betting 21 Dec 2026).
- Second review (21 Dec, branch claude/project-thread-9hyh0s): agent reload offers at a daily rate (0.097/day) and sign-ups capped 4/week (daily runs had inflated offers ~3.5x); reload/restriction draws keyed by UK date + bookmaker so both agents see the same luck; cash-split fallback takes the smallest lay; mb_compare cash lock, 1xBet and qualifier-odds mismatches fixed (see re-run above).
- Code cleanup (21 Dec, "delete all unncessary code"): removed the synthetic simulator (simulate.py, strategies.py, ledger.py, accounts.py, models.py, feeds/simulated.py), the Odds API scanner (scan.py, feeds/oddsapi.py) and arb-only quant helpers. Their old outputs stay in `results/` (delayed_all*, historical_*, live_arbs); code is in git history.

## Free-bet cash sharing, 21 Dec 2026
- Replay of last week (runs 8-18 Dec, Smarkets 2%, all leagues, £100): 3 sign-up qualifiers cost £0.27 total (realised within 1p of locked-in). Old picker placed 1 of 3 £20 free bets (Bet365 at 5.75, locks £16.11, liability £78.89); cash-sharing picker places all 3 at odds 3.25-3.4, locking £40.31 total (each ~£13.4, liability ~£32-34). Source: fixtures.csv 17-21 Dec prices.
- Per-strategy replay of last week (same seeds, £100, runs 8/11/15 Dec on season files + Fri 18 Dec on fixtures.csv 17-21 Dec; free-bet values are locked-in, results not yet published), 21 Dec 2026: current split-cash Smarkets £40.04 (3 free bets); old picker £15.84 (1 free bet, 2 waiting, liability £78.89); Betfair 5% split £38.21 (qualifiers -£0.84 vs -£0.27); free bets 6-15 £15.63 (1 placed, liability £94.10); free bets 2-4 and sign-ups-only identical to current (picker chose odds ~3.3; no reloads drawn). Biggest-first/combined not applicable (all sign-up offers are £20 in the agent).

## 12-month replay, 21 Dec 2026 (tools/year_replay.py; football-data 2025/26 + 2026/27, all leagues, Tue/Fri runs, £100 each)
- SUPERSEDED by the next line (code before PR 2's fixes, which overstated reloads): Smarkets settled +£401.92 (+£7.04 open), Betfair +£377.13 (+£6.08 open). Sign-up free bets +£113 (8 bookmakers in data), reload free bets ~£300 (assumed £5 reloads, 78 of them) = ~73% of profit. 2 of 8 accounts restricted.
- CURRENT (PR 2 + PR 5 merged; results/year_replay/ regenerated 21 Dec on the merged code): Smarkets +£368.93 (+£7.50 open), Betfair +£342.82 (+£7.14 open) (gap £26/yr); 5 of 8 restricted by Dec 2026.
- Monthly (PR 2, Smarkets): Dec £40, Jan £55, Feb £47, Mar £57, Apr £22, May £25, Jun £1, Jul £0 (off-season), Aug £45 (new-season sign-ups), Sep £35, Oct £7, Nov £17, Dec £17.
- Bug found: football-data had Paddy Power 5.0 on PSG away (Rennes v PSG, 23 Aug 2026) vs lay 1.57; the agent booked it as a +£21.61 "qualifier". Fix: drop bookmaker prices >25% above market average.
- 2026-12-21, 12-month replay with £100 deposited each month (start £100 + £100 on the 1st of each month, £1,300 in total; PR 2 code + bookmaker-price filter; script in /tmp, not committed). Profit: Smarkets +£388.55 (vs +£368.93 with no top-ups), Betfair +£360.82 (vs +£342.82). Equity at the end: £1,688.55 and £1,660.82. The only extra profit came in Jan 2026 (+£19.62 Smarkets). After that, cash stopped being the limit; offer supply (8 bookmakers, assumed reloads, 5 restricted) is. Source: football-data.co.uk season files 2025/26 + 2026/27.


## Phase 2 option 1: lay football outsiders on real exchange prices
- 2026-12-21, phase 2 option 1 replay (tools/phase2_lay_outsiders.py): lay football outsiders (fair prob <10% at Betfair close, multiplicative de-vig) at close +1 tick, 2% commission, 22 leagues, real BFEC prices 2024/25 to 15 Dec 2026. 1,444 bets, outsiders won 5.68%, avg lay odds 16.3, +1.25% per £1 of liability, t 1.90 (not proven). Positive every season: 2024/25 +0.83% (t 0.85), 2025/26 +1.43%, 2026/27 so far +1.94%. Last 12 months from £100: 551 bets; liability 2% of bank -> £116.78 (max drawdown 5.7%); 5% -> £143.33 (DD 14%); flat £1 stake -> £225.24 (DD 14%, but 49% DD in 2024/25). Bootstrap 1 yr at 2%: 13% chance of a loss, median £114 (uses in-sample mean, optimistic).
## Risk checks, 21 Dec 2026 (source `betting-exchanges/RISKS.md`, `paperbet/risk.py`)
- Palpable-error screen (bookmaker close > exchange lay x 1.15): 7 of 68,700 bookmaker quotes, 2024/25-2025/26, so rare in closing prices.
- Read-only audit of both agents on 21 Dec: no flagged open bets; at most GBP 10 at any one bookmaker.
- UK Gambling Commission (23 Jul 2025): 4.31% of 14.9m active 2024 accounts restricted; stake factoring 62% of restrictions.
- Betfair Expert Fee (from 6 Jan 2025): nil below GBP 25k gross profit over 52 weeks, 20% to 100k, 40% above.
- Open bets are not customer funds unless the operator's protection rating says so (Gambling Commission).
- 2026-12-21: With risk checks on, the 12-month replay (15 Dec 2025 start) is unchanged: 0 bets blocked; settled P&L Smarkets £368.93, Betfair £342.82. Source: tools/year_replay.py on PR 8 branch.

## Two-week copyable trial (from 22 Dec 2026)
- Real sign-up offers (paperbet/offers.py, read 21 Dec 2026 from oddschecker.com/free-bets and thatsagoal.com/free-bets; bookmakers' own sites aren't reachable from the cloud): Sky Bet £10 @2.0 -> 3x£10 (30 days); Betfred £10 @2.0, debit card, settle within 7 days -> £30 sports (+£20 bet builder), 7 days; Bet365 £10 -> £30 Bet Credits (min odds not stated); Paddy Power £5 @2.0, code YSKAST -> £30, 30 days, Pay by Bank/debit/Apple Pay only; BetVictor £10 @2.0 within 7 days, opt in -> £30 on selected markets, 7 days. Token splits marked unverified are taken as 3x£10. Bwin's offer wasn't found, so it's left out.
- Other current offers seen (not in the fixtures data, so unused): Betfair Sportsbook £20 @2.0 -> 6x£10; William Hill £10 -> 5x£10 bet builder only; SBK £10 @3.0 -> £40; Midnite £10 @2.0 -> £30.
- Prices stay football-data.co.uk's Tue/Fri snapshot. Each trial pick carries the worst back and lay odds at which it locks in no more than 5% of its stake (50p per £10) below plan.
- 2026-12-22: The Odds API accepts the key in the `x-api-key` header (its docs), and the proxy injects the saved network secret, but the API still answers INVALID_KEY ("upstream auth failed"). So the saved key value is wrong, not the method. Re-saving the raw key would give live UK bookmaker and Betfair/Matchbook lay prices.

