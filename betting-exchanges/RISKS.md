# Risk register: what can break a "risk-free" matched bet (21 Dec 2026)

Paper only. Each risk lists what the code does about it now. `paperbet/risk.py` holds the pre-bet checks and a read-only
audit: `python3 -m paperbet.risk agent_state agent_state_betfair`.

| Risk | What happens | In the code |
|---|---|---|
| **Palpable error (palp)** | A bookmaker voids a bet placed at an obviously wrong price. The exchange lay stands alone. | `check_matched_bet` blocks backs >15% above the lay. `naked_lay_exposure` gives the worst case. The arb simulator voids 2% of arb backs. In 2024–26 closing prices only 7 of 68,700 quotes tripped the 15% rule. |
| **Rule mismatch** | The two sites settle differently: tennis retirements, extra time, abandoned or postponed games, non-runners, Rule 4, dead heats. One leg is voided and the other settled. | Only football match odds, over/under 2.5 and both-teams-to-score are allowed. Known mismatches are blocked. |
| **Liquidity and matching** | The lay isn't matched in full, or the price moves before it is. The back is left unhedged. | Requires 3× the stake available on the lay. If liquidity is unknown, a warning says to place the lay first. Slippage is modelled in the simulator and agent. |
| **Timing and suspension** | Prices go stale. Markets suspend at kick-off and in play, and in-play bets wait in a delay queue. | Blocks prices older than 15 minutes and anything within 10 minutes of the start. The agent skips matches less than 2 hours ahead. |
| **Account restriction (gubbing) and stake factoring** | Stakes are cut or offers stop. In 2024, 4.3% of active UK accounts were restricted, mostly by stake factoring. | Restriction hazard in the simulators. Blocks backs over a known maximum stake or on restricted accounts. Mug-bet option in `mb_compare`. |
| **Operator insolvency** | Open bets and balances aren't protected customer funds unless the operator is rated so (Gambling Commission). | Warns when more than £50 would sit at an operator rated "not protected" or unknown. The audit lists money held at each bookmaker. |
| **Exchange minimum stakes** | A lay below the minimum can't be placed, so the bet can't be hedged. | Blocks lays under £2. |
| **Commission and fee changes** | Betfair's Expert Fee replaced the Premium Charge on 6 Jan 2025: 20% of gross profit over £25k a year, 40% over £100k. | Commission is set per agent: Smarkets 2%, or Betfair 5% in the parallel agent. The Expert Fee doesn't apply at this size. |
| **Bad data** | Downloads that are really web pages, or impossible odds. | `check_odds_csv` rejects HTML and files where more than 1% of odds are impossible. |
| **Settlement errors and disputes** | A bookmaker settles wrongly or late, and cash stays locked. | The agent settles from real results. A bet that is late to settle stays open and keeps its cash locked, which is the safe direction. Disputes need a human. |
| **Withdrawal delays and identity checks** | Money is stuck while documents are checked, so the bank can't be reused. | Not modelled. Assume 1–5 days per new account. |
| **Tax and legal** | UK betting winnings aren't taxed and losses get no relief (HMRC BIM22015), unless it's an organised business making profit from the gambling public. | Not modelled. Paper only. |
| **Human error** | Wrong selection, wrong market or a missing decimal point when placing by hand. | Not modelled. Real use would need a checklist: lay first, check the selection, check the stake against the calculator. |
