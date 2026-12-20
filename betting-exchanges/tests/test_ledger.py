import pytest

from paperbet.ledger import InsufficientFunds, Ledger
from paperbet.models import Event, Venue, VenueKind
from paperbet.odds import free_bet_snr, hedge

VENUES = {
    "Bookie": Venue("Bookie", VenueKind.BOOKMAKER, 0.0),
    "Exch": Venue("Exch", VenueKind.EXCHANGE, 0.02),
}


def _event(winner):
    return Event("e1", 0, "test", ["A", "B"], [0.5, 0.5], winner=winner)


@pytest.mark.parametrize("winner", [0, 1])
def test_arb_settles_to_locked_profit(winner):
    led = Ledger(100, VENUES)
    h = hedge(10, 3.2, 3.0, 0.02)
    t = led.new_trade("arb", 0, "e1", "", h.locked_profit)
    led.place(t, 0, "Bookie", "back", h.back_stake, 3.2)
    led.place(t, 0, "Exch", "lay", h.lay_stake, 3.0)
    assert led.cash == pytest.approx(100 - h.capital_needed, abs=0.01)
    led.settle([_event(winner)])
    assert t.settled
    assert t.pnl == pytest.approx(h.locked_profit, abs=0.02)
    assert led.cash == pytest.approx(100 + h.locked_profit, abs=0.02)


@pytest.mark.parametrize("winner", [0, 1])
def test_free_bet_settles_to_locked_profit(winner):
    led = Ledger(50, VENUES)
    h = free_bet_snr(10, 6.0, 6.2, 0.02)
    t = led.new_trade("mb", 0, "e1", "", h.locked_profit)
    led.place(t, 0, "Bookie", "back", 10, 6.0, free_bet=True)
    led.place(t, 0, "Exch", "lay", h.lay_stake, 6.2)
    led.settle([_event(winner)])
    assert t.pnl == pytest.approx(h.locked_profit, abs=0.02)


def test_cannot_overspend():
    led = Ledger(5, VENUES)
    t = led.new_trade("arb", 0, "e1", "", 0)
    with pytest.raises(InsufficientFunds):
        led.place(t, 0, "Bookie", "back", 10, 2.0)


def test_void_returns_stake_and_leaves_lay_open():
    led = Ledger(100, VENUES)
    t = led.new_trade("arb", 0, "e1", "", 0)
    b = led.place(t, 0, "Bookie", "back", 10, 3.0)
    led.place(t, 0, "Exch", "lay", 10, 3.0)
    led.void(b)
    led.settle([_event(0)])  # selection wins: naked lay loses its liability
    assert t.pnl == pytest.approx(-20)
