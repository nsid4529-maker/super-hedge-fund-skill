from paperbet.feeds.oddsapi import parse_events
from paperbet.scan import find_arbs

# Shape follows The Odds API v4 docs; prices are made up.
PAYLOAD = [{
    "id": "abc", "sport_key": "soccer_epl", "commence_time": "2026-12-26T15:00:00Z",
    "home_team": "Home FC", "away_team": "Away FC",
    "bookmakers": [
        {"key": "williamhill", "title": "William Hill", "markets": [
            {"key": "h2h", "outcomes": [
                {"name": "Home FC", "price": 2.30}, {"name": "Away FC", "price": 3.2},
                {"name": "Draw", "price": 3.3}]}]},
        {"key": "betfair_ex_uk", "title": "Betfair", "markets": [
            {"key": "h2h", "outcomes": [
                {"name": "Home FC", "price": 2.16}, {"name": "Away FC", "price": 3.5},
                {"name": "Draw", "price": 3.45}]},
            {"key": "h2h_lay", "outcomes": [
                {"name": "Home FC", "price": 2.18, "bet_limit": 120.0},
                {"name": "Away FC", "price": 3.55}, {"name": "Draw", "price": 3.5}]}]},
    ],
}]


def test_parse_events_marks_exchanges_and_lay_prices():
    events, venues = parse_events(PAYLOAD)
    assert venues["betfair_ex_uk"].is_exchange and venues["betfair_ex_uk"].commission == 0.05
    assert not venues["williamhill"].is_exchange
    ev = events[0]
    assert ev.selections == ["Home FC", "Away FC", "Draw"]
    home = ev.quotes[0]
    assert home["betfair_ex_uk"].lay == 2.18 and home["betfair_ex_uk"].lay_size == 120.0
    assert home["williamhill"].lay is None
    assert abs(sum(ev.true_probs) - 1) < 1e-9


def test_find_arbs_spots_bookie_over_lay():
    events, venues = parse_events(PAYLOAD)
    arbs = find_arbs(events, venues, 0.0)
    assert len(arbs) == 1
    a = arbs[0]
    assert a["selection"] == "Home FC" and a["back_venue"] == "williamhill"
    # 2.30 * 0.95 / (2.18 - 0.05) - 1 = 2.58%
    assert a["margin_pct"] == 2.58
