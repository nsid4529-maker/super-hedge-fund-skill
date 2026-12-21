"""Pre-bet risk checks and a read-only audit of the paper agents (added 21 Dec 2026).

Built from a review of risks that sports traders overlook (see RISKS.md). A matched bet is only risk-free if both legs
stand on the same terms. This module checks the things that break that:

- Palpable error ("palp"): a bookmaker price far above the exchange is likely to be voided, leaving a naked lay.
- Liquidity and matching: the lay must be available in size at the price; place the lay first only when it can be
  matched in full, otherwise the back leg is left unhedged.
- Rule mismatch: bookmaker and exchange settle some events differently (tennis retirements, abandoned or postponed
  matches, extra time, dead heats). Only markets with matching rules are allowed.
- Timing: prices go stale; markets suspend at kick-off and in play; bets placed near kick-off risk one leg missing.
- Operator protection: open bets are not customer funds (UK Gambling Commission), so cap the balance left at operators
  rated "not protected".
- Stake sizes: exchange minimum stakes, bookmaker maximum stakes and restricted (gubbed) accounts.

It reads agent state but never writes it. Paper only.

    python3 -m paperbet.risk agent_state agent_state_betfair
"""

from __future__ import annotations

import argparse
import csv
import io
import json
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

# Markets whose settlement rules match between UK bookmakers and exchanges (90 minutes plus stoppage time, football).
SAFE_MARKETS = {("football", "match_odds"), ("football", "over_under_2.5"), ("football", "btts")}
# Known mismatches: rule differences that can leave one leg void and the other settled.
RULE_MISMATCH = {
    ("tennis", "match_odds"): "Retirements: many bookmakers void after a retirement, Betfair settles if one set is complete.",
    ("football", "to_qualify"): "Extra time and penalties: settlement can differ from the 90-minute market.",
    ("football", "goalscorer"): "Non-runner and own-goal rules differ between bookmakers and exchanges.",
    ("horse_racing", "win"): "Rule 4 deductions and non-runners differ; each-way terms differ.",
    ("cricket", "match_odds"): "Ties, rain and abandoned matches settle differently.",
}


@dataclass
class RiskConfig:
    palp_ratio: float = 1.15          # bookmaker back > 15% above exchange lay looks like a pricing error
    min_liquidity_multiple: float = 3.0
    min_exchange_stake: float = 2.0   # Betfair's minimum is £1 for most bets and £2 for some; Smarkets about £2 for lays
    max_price_age_min: float = 15.0
    min_minutes_to_start: float = 10.0
    unprotected_cap: float = 50.0     # most cash to leave at an operator rated "not protected"
    protection: dict = field(default_factory=dict)  # operator -> "not protected" / "medium" / "high"


@dataclass
class Check:
    ok: bool
    problems: list[str]
    warnings: list[str]


def check_matched_bet(back_odds: float, lay_odds: float, lay_stake: float, *, lay_available: float | None = None,
                      sport: str = "football", market: str = "match_odds", price_time: datetime | None = None,
                      start_time: datetime | None = None, now: datetime | None = None, bookmaker: str | None = None,
                      balance_at_bookmaker: float = 0.0, max_stake: float | None = None, back_stake: float = 0.0,
                      restricted: bool = False, cfg: RiskConfig = RiskConfig()) -> Check:
    """Decide whether a matched bet is safe to place. Problems block the bet; warnings do not."""
    p, w = [], []
    if back_odds <= 1.0 or lay_odds <= 1.0:
        p.append("odds at or below 1.0")
    elif back_odds > lay_odds * cfg.palp_ratio:
        p.append(f"palpable-error risk: back {back_odds} is {back_odds / lay_odds - 1:.0%} above lay {lay_odds}; "
                 "a void would leave the lay unhedged")
    key = (sport, market)
    if key in RULE_MISMATCH:
        p.append("rule mismatch: " + RULE_MISMATCH[key])
    elif key not in SAFE_MARKETS:
        w.append(f"market {sport}/{market} not on the checked list: confirm both sites settle it the same way")
    if lay_stake < cfg.min_exchange_stake:
        p.append(f"lay stake £{lay_stake:.2f} below the exchange minimum £{cfg.min_exchange_stake:.2f}")
    if lay_available is None:
        w.append("lay liquidity unknown: place the lay first and only back once it is fully matched")
    elif lay_available < cfg.min_liquidity_multiple * lay_stake:
        p.append(f"thin lay: £{lay_available:.0f} available, need {cfg.min_liquidity_multiple:.0f}x £{lay_stake:.0f}")
    if now is not None and price_time is not None and (now - price_time).total_seconds() / 60 > cfg.max_price_age_min:
        p.append(f"stale price: {(now - price_time).total_seconds() / 60:.0f} minutes old")
    if now is not None and start_time is not None:
        mins = (start_time - now).total_seconds() / 60
        if mins < 0:
            p.append("event has started: in-play suspensions and bet delays can leave one leg unmatched")
        elif mins < cfg.min_minutes_to_start:
            p.append(f"only {mins:.0f} minutes to start: the market may suspend before both legs are on")
    if restricted:
        p.append("account restricted: stake may be cut or refused")
    if max_stake is not None and back_stake > max_stake:
        p.append(f"back stake £{back_stake:.2f} above the account's maximum £{max_stake:.2f}")
    if bookmaker and cfg.protection.get(bookmaker, "not protected") == "not protected" \
            and balance_at_bookmaker + back_stake > cfg.unprotected_cap:
        w.append(f"£{balance_at_bookmaker + back_stake:.0f} would sit at {bookmaker}, rated not protected or unknown: "
                 f"withdraw above £{cfg.unprotected_cap:.0f}")
    return Check(not p, p, w)


def naked_lay_exposure(lay_odds: float, lay_stake: float, commission: float) -> tuple[float, float]:
    """If the bookmaker voids the back leg, the lay stands alone: (loss if the selection wins, gain if it loses)."""
    return -lay_stake * (lay_odds - 1), lay_stake * (1 - commission)


# --- data gates -------------------------------------------------------------------------------------------------------
class DataError(Exception):
    pass


def check_odds_csv(path, required=("Date", "HomeTeam", "AwayTeam"), min_bytes=200) -> int:
    """A football-data style CSV must be text CSV (not an HTML error or parking page) with the required columns and sane
    odds. Returns the number of rows; raises DataError otherwise."""
    p = Path(path)
    return check_odds_bytes(p.read_bytes() if p.exists() else b"", str(p), required, min_bytes)


def check_odds_bytes(raw: bytes, p: str = "download", required=("Date", "HomeTeam", "AwayTeam"), min_bytes=200) -> int:
    """check_odds_csv for bytes already in memory, such as a download."""
    if len(raw) < min_bytes:
        raise DataError(f"{p}: missing or only {len(raw)} bytes")
    head = raw[:300].lstrip().lower()
    if head.startswith(b"<!doctype") or head.startswith(b"<html") or b"<head" in head:
        raise DataError(f"{p}: is an HTML page, not odds data")
    rows = list(csv.DictReader(io.StringIO(raw.decode("latin-1"))))
    if not rows or any(c not in rows[0] for c in required):
        raise DataError(f"{p}: missing columns {[c for c in required if not rows or c not in rows[0]]}")
    bad = 0
    for r in rows:
        for k, v in r.items():
            if k and k[-1:] in "HDA" and k[:-1] in ("B365", "BW", "WH", "PS", "BFE", "Avg", "Max", "B365C", "PSC", "BFEC", "AvgC"):
                try:
                    x = float(v)
                except (TypeError, ValueError):
                    continue
                if not 1.0 < x < 1001:
                    bad += 1
    if bad > 0.01 * len(rows):
        raise DataError(f"{p}: {bad} impossible odds values")
    return len(rows)


# --- read-only audit --------------------------------------------------------------------------------------------------
def audit(state_dir, cfg: RiskConfig = RiskConfig()) -> dict:
    """Read an agent's state.json and flag open bets that fail the pre-bet checks, plus money left at each bookmaker."""
    d = Path(state_dir)
    s = json.loads((d / "state.json").read_text())
    flags, exposure = [], {}
    for b in s.get("bets", []):
        if b.get("status") != "open":
            continue
        c = check_matched_bet(b["back_odds"], b["lay_odds"], b["lay_stake"], back_stake=b.get("back_stake", 0),
                              bookmaker=b.get("bookmaker"), cfg=cfg)
        stake = 0.0 if b.get("free_bet") else b.get("back_stake", 0.0)
        exposure[b.get("bookmaker")] = exposure.get(b.get("bookmaker"), 0.0) + stake
        if c.problems:
            flags.append({"bet_id": b["bet_id"], "problems": c.problems})
        worst, _ = naked_lay_exposure(b["lay_odds"], b["lay_stake"], b.get("commission", 0.0))
        if -worst > s.get("cash", 0) + b.get("capital", 0):
            flags.append({"bet_id": b["bet_id"], "problems": [f"a void would leave a £{-worst:.2f} naked lay"]})
    over = {k: v for k, v in exposure.items() if v > cfg.unprotected_cap and cfg.protection.get(k, "not protected") == "not protected"}
    return {"state": str(d), "open_bets": sum(b.get("status") == "open" for b in s.get("bets", [])), "flags": flags,
            "money_at_bookmakers": exposure, "over_unprotected_cap": over}


def main(argv=None):
    ap = argparse.ArgumentParser(description="Read-only risk audit of paper agent state")
    ap.add_argument("states", nargs="+")
    a = ap.parse_args(argv)
    for s in a.states:
        print(json.dumps(audit(s), indent=1))


if __name__ == "__main__":
    main()
