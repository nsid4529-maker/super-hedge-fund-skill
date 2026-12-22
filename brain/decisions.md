# Decisions (betting pod)

Exact decisions by Siddarth, with dates.

- 2026-12 (start): "create a branch to focus on betting exchanges". Conclusion accepted: side hustle, not a fund pod; matched betting is the only sure edge.
- 2026-12: Approved building the simulator; simulations with a £100 bankroll.
- 2026-12-20: Asked the agent to "independently run and manage this strategy" -> `paperbet.agent`, paper only, £100 start.
- 2026-12-21: Approved switching paper-agent lays to Smarkets 2% (merged via PR 1). Bets placed before keep 5%.
- 2026-12-21: All leagues in fixtures.csv, not just UK.
- 2026-12-21 2:52 PM: "Manage this strategy completely by yourself - track returns etc", "start with today". Returns ledger added.
- 2026-12-21: "create two branches for each pod - make sure each has its own brain" -> this branch (`pod/betting`) with `brain/`.
- 2026-12-21: Memory rules (apply to this brain): read memory before acting; keep facts, decisions, open loops and synthesis separate and indexed; save exact decisions, constraints and sources; never store secrets; update at the end of each task; flag conflicts and ask before overwriting.
- 2026-12-21: Chose "Move both to pod/betting" (scheduled agent and PR 2 move to this branch).
- 2026-12-21: "run daily": paper agent schedule changed from Tue + Fri to every day at 7:23 PM UK.
- 2026-12-21: "yes" to "Placing free bets at slightly lower odds would let more of them run at once, for a little less profit each. Should I change the live agent to do that?" -> free-bet picker shares free cash across waiting free bets (odds range 2.0-10.0).
- 2026-12-21 5:16 PM: "MERGE and commit both models" (on: Smarkets lays + cash split +£40.04; Betfair lays + cash split +£38.21) -> PR 3 merged; Betfair 5% runs as a parallel paper agent (`--profile betfair`, state in `agent_state_betfair/`), Smarkets stays the main agent.

- 2026-12-21 5:39 PM: "this is not a sustainable strategy - this is a one month strategy so keep it like that. then it needs to change". Matched betting phase ends 2027-01-21 (`phase_end`); after that only earned free bets are used and open bets settled. Phase 2 not yet chosen.

- 2026-12-21 5:45 PM: "yes replacing all outdated findings with new information. merge the PRs." -> PRs 2, 5, 6 merged; superseded brain facts marked.

- 2026-12-22 00:06: "ok stick with paper betting for now" (after asking how to use real money). Paper only continues.
- 2026-12-22 00:06: "I want you to be up to date so it is worth checking the offers etc since I wqant the agent's picks to be safe to copy. let us run on a 2 week trial basis" -> trial profile (`--profile trial`, agent_state_trial/), 22 Dec 2026 to 5 Jan 2027, real offers only, copy sheet COPY.md with worst odds per pick.
- 2026-12-22 00:07: "ok switch to updates twice a week then" -> scheduled run moved from daily to Tue and Fri 7:23 PM UK (when fixtures.csv updates).

- 2026-12-22 01:31 (in the arb thread, answering whether matched betting should carry on past 21 Jan while real offers remain, then move the bank into world shares): "Ok fine one fund for matched betting and one for all shares to stay liquid." Read as yes: the 2027-01-21 end date is removed for the Smarkets and Betfair agents; matched betting continues while real offers last. Laying outsiders is not the next phase. This replaces the 21 Dec one-month decision.

## Constraints
- Paper only. Real betting is never done (not allowed).
- Never overwrite `agent_state/` with a demo or test run.
- New edge tests must be pre-registered and added to the trial count.
- 2026-12-21 7:15 PM: "yes" to narrowing the live agents' free-bet odds from 2.0-10.0 to 2.0-4.0 (after the fixed mb_compare: £606 vs £288 / 8 wk with £100).
