from datetime import datetime, timedelta
from pathlib import Path

import pytest

from paperbet import risk


def test_clean_matched_bet_passes():
    c = risk.check_matched_bet(2.0, 2.06, 9.8, lay_available=200)
    assert c.ok and not c.problems


def test_palp_thin_lay_and_small_stake_block():
    assert any("palpable" in p for p in risk.check_matched_bet(3.0, 2.4, 10, lay_available=100).problems)
    assert any("thin lay" in p for p in risk.check_matched_bet(2.0, 2.06, 10, lay_available=20).problems)
    assert any("minimum" in p for p in risk.check_matched_bet(2.0, 2.06, 1.5, lay_available=100).problems)


def test_rule_mismatch_and_timing():
    assert not risk.check_matched_bet(1.8, 1.85, 10, lay_available=100, sport="tennis").ok
    now = datetime(2026, 12, 21, 19, 55)
    c = risk.check_matched_bet(2.0, 2.06, 10, lay_available=100, now=now, start_time=now + timedelta(minutes=5),
                               price_time=now - timedelta(minutes=30))
    assert any("stale" in p for p in c.problems) and any("minutes to start" in p for p in c.problems)


def test_unprotected_operator_warning_and_naked_lay():
    c = risk.check_matched_bet(2.0, 2.06, 10, lay_available=100, bookmaker="X", balance_at_bookmaker=60, back_stake=10)
    assert c.ok and any("not protected" in w for w in c.warnings)
    lose, win = risk.naked_lay_exposure(5.0, 10, 0.02)
    assert lose == -40 and win == pytest.approx(9.8)


def test_html_saved_as_csv_is_caught(tmp_path: Path):
    p = tmp_path / "E0.csv"
    p.write_text("<!DOCTYPE html><html><head><title>Parked domain</title></head>" + " " * 300)
    with pytest.raises(risk.DataError):
        risk.check_odds_csv(p)
    ok = tmp_path / "ok.csv"
    ok.write_text("Date,HomeTeam,AwayTeam,B365H,B365D,B365A\n" + "01/01/2026,A,B,2.0,3.4,4.0\n" * 10)
    assert risk.check_odds_csv(ok) == 10
