# Synthesis (betting pod), as of 21 Dec 2026

Siddarth's framing (21 Dec): matched betting is a one-month phase, not a sustainable strategy. The agent takes new offers only until 2027-01-21, then just uses earned free bets and settles. The year replay agrees: profit is front-loaded (sign-ups), and after the first month the limit is the number of offers, not cash (adding £100 a month gained only ~£20 a year). Phase 2 must be a repeatable edge; none has passed yet.

Matched betting is the only edge that holds up on real odds: it converts bookmaker free bets into near-certain cash, and most of the value is in one-off sign-up offers. Expect a few hundred pounds over the first months, then less as accounts get restricted. Every "predictive" edge tested so far (bookie-vs-exchange arbs, value betting against Pinnacle, tennis longshots) has failed; laying football longshots shows a real bias but is not yet proven to pay after commission.

Laying at Smarkets (2%) beats Betfair (5%) in almost every paired simulation, so the agent lays there. With £100 the binding constraint is cash tied up in open bets, not the supply of offers, which is why small, quick-settling qualifiers come first and high-odds free bets lose. Since 21 Dec the agent splits free cash across waiting free bets (PR 3): on last week's prices that ran 3 free bets at once (+£40.04) instead of 1 (+£15.84).

Two paper agents now run side by side from £100: the main one lays at Smarkets 2% (`agent_state/`), a parallel one lays at Betfair 5% (`agent_state_betfair/`), so the commission gap is measured live rather than only simulated. Both have qualifiers open on Chelsea v Aston Villa (21 Dec). The first real test of the returns ledger comes when those settle and the free bets are used.
