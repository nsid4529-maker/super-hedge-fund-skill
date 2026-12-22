"""Real UK sign-up offers for the two-week copyable paper trial (22 Dec 2026 to 5 Jan 2027).

Unlike the main agents, whose offers are assumed, the trial agent only uses the
offers below. They were read from comparison sites on 21 Dec 2026 (bookmakers'
own sites can't be reached from the cloud), so before copying a pick, check
the offer on the bookmaker's own site. Fields marked "unverified" are
conservative guesses: the token split and free-bet minimum odds weren't stated.

Only bookmakers whose prices appear in football-data.co.uk's fixtures file are
listed, because the agent can only pick matches it has a back price for.

Sources (checked 21 Dec 2026):
- https://www.oddschecker.com/free-bets
- https://www.thatsagoal.com/free-bets
"""

from __future__ import annotations

from dataclasses import dataclass, field

CHECKED = "2026-12-21"


@dataclass(frozen=True)
class Offer:
    qual_stake: float                  # qualifying bet, cash
    qual_min_odds: float               # decimal
    free_bets: tuple[float, ...]       # tokens credited once the qualifier settles
    free_min_odds: float = 1.0         # free-bet minimum odds (1.0 = none stated)
    expiry_days: int = 7               # free bets expire this many days after credit
    settle_within_days: int = 7        # qualifier must settle within this
    terms: str = ""                    # what to check / how to qualify
    unverified: tuple[str, ...] = field(default_factory=tuple)


REAL_OFFERS: dict[str, Offer] = {
    "Sky Bet": Offer(10.0, 2.0, (10.0, 10.0, 10.0), expiry_days=30, settle_within_days=30,
                     terms="First £10 single at 1/1 (2.0) or bigger; 3 x £10 tokens, 30 days, no virtuals."),
    "Betfred": Offer(10.0, 2.0, (10.0, 10.0, 10.0), expiry_days=7,
                     terms="Deposit by debit card; first £10+ sports bet at Evens (2.0)+, settled within 7 days; "
                           "£30 sports free bets (+£20 bet builder, ignored), 7 days.",
                     unverified=("£30 split into 3 x £10",)),
    "Bet365": Offer(10.0, 2.0, (10.0, 10.0, 10.0), expiry_days=30, settle_within_days=30,
                    terms="Bet £10, get £30 in Bet Credits on settlement; min odds and payment exclusions apply.",
                    unverified=("qualifying min odds (2.0 used)", "Bet Credits used as 3 x £10",
                                "expiry (30 days used)")),
    "Paddy Power": Offer(5.0, 2.0, (10.0, 10.0, 10.0), expiry_days=30, settle_within_days=30,
                         terms="Code YSKAST; £5 bet at EVS (2.0); £30 free bets, 30 days; "
                               "only Pay by Bank, debit card or Apple Pay qualify.",
                         unverified=("£30 split into 3 x £10",)),
    "BetVictor": Offer(10.0, 2.0, (10.0, 10.0, 10.0), expiry_days=7,
                       terms="Opt in; deposit and £10+ bet at 1/1 (2.0) within 7 days of joining; "
                             "£30 free bets on selected markets, 7 days, no cash out.",
                       unverified=("£30 split into 3 x £10", "match odds is one of the selected markets")),
}
