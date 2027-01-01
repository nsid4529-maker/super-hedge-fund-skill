# Log (betting pod)

## Paper agent runs
- Run 1, 2026-12-20: 2 qualifiers placed (Chelsea v Villa), equity £100, exposure £60.49.
- Run 2, 2026-12-21: 1 qualifier (Betfred), equity £100, exposure £80.98, cumulative P&L £0.
- smarkets run 3, 2026-12-21: equity £100.00, cumulative P&L £0.00, settled £0.00, open exposure £80.98 (no usable fixtures; Chelsea v Villa within 2h).
- betfair run 2, 2026-12-21: equity £100.00, cumulative P&L £0.00, settled £0.00, open exposure £60.49.
- smarkets run 4, 2026-12-22: equity £98.03, cumulative P&L -£1.97, settled -£1.97 (3 Chelsea v Villa qualifiers, realised vs locked gap +£0.01), open exposure £74.07; 2 £20 free bets placed (locked £25.93).
- betfair run 3, 2026-12-22: equity £98.51, cumulative P&L -£1.49, settled -£1.49 (gap £0.00), open exposure £77.65; 2 £20 free bets placed (locked £26.35).
- trial run 1, 2026-12-22: equity £100.00, cumulative P&L £0.00, settled £0.00, open exposure £72.83; 2 real-offer qualifiers (Bet365, Betfred) on Arbroath v Inverness CT draw, locked -£1.83.
- smarkets run 5, 2026-12-25: equity £123.97, cumulative P&L +£23.97, settled +£25.94 (2 free bets, gap +£0.02 total since start), open exposure £75.10; new: Betfred £20 free bet (Fulham v Brighton draw, £13.89), BetVictor qualifier (+£0.01).
- betfair run 4, 2026-12-25: equity £124.87, cumulative P&L +£24.87, settled +£26.36, open exposure £55.21; new: Betfred and BetVictor qualifiers (-£0.71).
- trial run 2, 2026-12-25: equity £98.17, cumulative P&L -£1.83, settled -£1.83 (2 qualifiers, gap £0.00), open exposure £97.53; 6 x £10 free bets placed (3 Bet365, 3 Betfred), locked £39.47; BetVictor and Paddy Power sign-ups waited for cash.
- smarkets run 6, 2026-12-29: equity £137.88, cumulative P&L +£37.88, settled +£13.91, open exposure £131.08; new: BetVictor £20 free bet, Paddy Power + Sky Bet sign-ups, Betfred reload (locked £12.22).
- betfair run 5, 2026-12-29: equity £124.16, cumulative P&L +£24.16, settled -£0.71, open exposure £114.63; new: Betfred + BetVictor £20 free bets, Sky Bet sign-up (locked £26.37).
- trial run 3, 2026-12-29: equity £137.61, cumulative P&L +£37.61, settled +£39.44 (6 free bets, realised vs locked -£0.03, rounding), open exposure £56.91; new: BetVictor and Paddy Power qualifiers (-£0.91).
- smarkets run 7, 2027-01-01: equity £150.09, cumulative P&L +£50.09, settled +£12.21, open exposure £146.44; new: PP + Sky Bet £20 free bets (Monaco v Nice), Betfred £5 reload free bet, Bet365 + Betfred reload qualifiers (locked £31.56).
- betfair run 6, 2027-01-01: equity £150.54, cumulative P&L +£50.54, settled +£26.38, open exposure £122.27; new: Sky Bet £20 free bet, PP sign-up, Bet365 + Betfred reloads (locked £12.73).
- trial run 4, 2027-01-01: equity £136.69, cumulative P&L +£36.69, settled -£0.92, open exposure £121.65; 6 x £10 free bets (3 BetVictor, 3 Paddy Power) locked £41.85; Sky Bet sign-up waited for cash. Realised vs locked -£0.04 over 10 bets (lay-stake rounding).

## Tasks
- 2026-12-21: Branch `pod/betting` created from `claude/project-thread-4v1jtq` at 066dfc1. Brain seeded from project notes, results and agent state.
- 2026-12-21: Scheduled agent moved to `pod/betting` and set to daily; PR 2 retargeted here.
- 2026-12-21: Free-bet picker made cash-aware (shares free cash across waiting free bets); PR into `pod/betting`.
- 2026-12-21: Per-strategy replay of last week (6 variants, £100 each); see facts.md.
- 2026-12-21: PR 3 merged. Added parallel Betfair 5% agent; Betfair run 1: 2 qualifiers (Chelsea v Villa), equity £100, exposure £60.49.
- 2026-12-21: matched betting capped at one month (phase_end 2027-01-21), phase 2 options put to Siddarth.
- 2026-12-21: simulated phase 2 option 1 (lay football outsiders): +£16.78 last 12 months at 2% liability, t 1.90 overall; option 2 waiting on BSP download.
- 2026-12-21: 12-month replay (both agents) + bookmaker-price sanity filter; see facts.md.
- 2026-12-21: monthly £100 top-up replay (year): adds ~£20/yr profit; offer supply, not cash, is the binding limit after month 2.
- 2026-12-21: merged PRs 2, 5, 6 into pod/betting ("merge the PRs"); regenerated year replay on merged code; brain refreshed, superseded findings marked.
- 2026-12-21: Added paperbet/risk.py (pre-bet checks, data gate, read-only audit) and RISKS.md from the fundamentals/overlooked-risks review. Not wired into agent.py yet (PRs 2 and 5 open).
- 2026-12-21: Wired risk checks into agent.py (PR 8): pre-bet check in Agent._book, data gate in _fetch_csv. 12-month replay unchanged (checks blocked 0 bets): Smarkets £368.93, Betfair £342.82.
- 2026-12-21: Second code review fixes + mb_compare fixes and re-run (results/mb_compare regenerated); deleted the synthetic simulator, arb strategies and Odds API scanner ("delete all unncessary code").
- 2026-12-21: Agents' free-bet odds narrowed to 2.0-4.0 (Siddarth's yes).
- 2026-12-22: built the two-week copyable trial (real offers, COPY.md worst odds); schedule moved to Tue/Fri 7:23 PM.
- 2026-12-22: removed the 2027-01-21 end date for the main agents ("one fund for matched betting"); trial keeps 2027-01-05.
