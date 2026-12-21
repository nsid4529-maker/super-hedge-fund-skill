from paperbet.models import Quote, Venue, VenueKind
from paperbet.odds import hedge
from paperbet.strategies import _best_lay


def test_best_lay_picks_the_exchange_that_keeps_most():
    venues = {"betfair": Venue("betfair", VenueKind.EXCHANGE, 0.05),
              "smarkets": Venue("smarkets", VenueKind.EXCHANGE, 0.02),
              "bookie": Venue("bookie", VenueKind.BOOKMAKER)}
    quotes = {"betfair": Quote(2.98, 100, 3.0, 100), "smarkets": Quote(3.0, 100, 3.04, 100),
              "bookie": Quote(3.0, 50)}
    name, lay, _ = _best_lay(quotes, venues)
    assert name == "smarkets"
    # and that really is the better qualifier
    assert hedge(10, 3.0, 3.04, 0.02).locked_profit > hedge(10, 3.0, 3.0, 0.05).locked_profit
