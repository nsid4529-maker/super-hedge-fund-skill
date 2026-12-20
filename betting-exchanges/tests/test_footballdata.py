import csv
import io

from paperbet.feeds.footballdata import HistoricalFeed, rows_to_events

HEADER = "Div,Date,HomeTeam,AwayTeam,FTR,B365H,B365D,B365A,WHH,WHD,WHA,AvgH,AvgD,AvgA,BFEH,BFED,BFEA"
ROWS = [
    "E0,16/08/2025,Home FC,Away FC,H,2.10,3.40,3.60,2.05,3.30,3.70,2.05,3.35,3.60,2.14,3.55,3.80",
    # stale exchange price (1.04 for a ~5.0 shot) must be dropped
    "E0,16/08/2025,Stale FC,Other FC,A,1.70,3.80,5.00,1.70,3.80,5.00,1.70,3.80,5.00,1.75,4.00,1.04",
    "E0,23/08/2025,Next FC,Last FC,D,2.50,3.20,2.90,2.50,3.20,2.90,2.45,3.20,2.90,2.56,3.35,3.00",
]


def _rows():
    return list(csv.DictReader(io.StringIO("\n".join([HEADER] + ROWS))))


def test_rows_to_events_parses_and_filters():
    events = list(rows_to_events(_rows(), "E0", False, 0.05, 1, 0.05))
    assert len(events) == 2
    d, ev = events[0]
    assert ev.actual_winner == 0 and ev.selections == ["Home", "Draw", "Away"]
    assert ev.quotes[0]["Betfair"].back == 2.14 and ev.quotes[0]["Betfair"].lay == 2.16
    assert ev.quotes[0]["Bet365"].back == 2.10 and ev.quotes[0]["William Hill"].back == 2.05
    assert abs(sum(ev.true_probs) - 1) < 1e-9


def test_historical_feed_days(tmp_path):
    p = tmp_path / "E0_2526.csv"
    p.write_text("\n".join([HEADER] + ROWS), encoding="latin-1")
    feed = HistoricalFeed([p])
    assert feed.num_matches == 2 and feed.num_days == 8
    assert len(feed.events_for_day(0)) == 1 and len(feed.events_for_day(7)) == 1
    assert feed.events_for_day(3) == []
    assert feed.events_for_day(0)[0].winner is None  # result hidden until settlement
