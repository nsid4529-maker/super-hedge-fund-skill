# Synthesis (betting pod), as of 21 Dec 2026

Matched betting is the only edge that holds up on real odds, and since 22 Dec it runs with no end date, for as long as real offers last, as one of two funds (the other a world-shares tracker handled outside this pod). The 12-month replay on the merged code (+£369 at Smarkets, +£343 at Betfair, from £100) shows why: profit is front-loaded in sign-up offers, about 70% of the rest depends on assumed reload offers, and accounts get restricted. Cash is only the limit in the first month; after that the limit is the number of bookmakers (adding £100 a month gained ~£20 a year).

Since 22 Dec a third paper agent runs a two-week trial (to 5 Jan 2027) built to be copyable by hand: only real, currently listed sign-up offers, no assumed reloads or restrictions, and each pick carries the worst back and lay odds at which it still works, because prices are only a twice-weekly snapshot. All three agents now run Tuesdays and Fridays at 7:23 PM, when new prices arrive.

Laying at Smarkets (2%) beats Betfair (5%) by about £26 a year in the replay and £27 over 8 weeks in the strategy comparison, almost all on qualifiers. With £100 the biggest lever is how much cash each free bet ties up: once the comparison holds cash until each match is played, free bets at odds 2-4 earn about twice as much over 8 weeks as at 3-10 (£606 vs £288), and high-odds free bets lose. The agent's cash split moves it that way already; narrowing its free-bet odds further is open. Two paper agents run daily side by side (`agent_state/` Smarkets, `agent_state_betfair/` Betfair) to measure that gap live.

Laying football outsiders was the best non-matched-betting candidate (+1.25p per £1 risked over 1,444 bets, t 1.90, not proven) but is no longer planned as a next phase.
