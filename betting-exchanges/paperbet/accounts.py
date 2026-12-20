"""Bookmaker account restriction ("gubbing") model.

Bookmakers profile customers and cut stakes for those who only take offers or
who back prices that are clearly above the exchange. The hazards below are
assumptions to tune, not published numbers: each arb or offer has a fixed
chance of getting the account restricted, after which the max stake drops to a
token amount and offers stop.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field


@dataclass
class RestrictionConfig:
    hazard_per_arb: float = 0.08
    hazard_per_signup: float = 0.01
    hazard_per_reload: float = 0.04
    restricted_max_stake: float = 2.0


@dataclass
class Account:
    name: str
    max_stake: float
    restricted: bool = False
    restricted_day: int | None = None
    arbs: int = 0
    signup_done: bool = False
    reloads: int = 0


@dataclass
class BookmakerAccounts:
    config: RestrictionConfig
    rng: random.Random
    accounts: dict[str, Account] = field(default_factory=dict)

    @classmethod
    def from_limits(cls, limits: dict[str, float], config: RestrictionConfig,
                    rng: random.Random) -> "BookmakerAccounts":
        return cls(config, rng, {n: Account(n, s) for n, s in limits.items()})

    def max_stake(self, name: str) -> float:
        a = self.accounts[name]
        return self.config.restricted_max_stake if a.restricted else a.max_stake

    def is_open(self, name: str) -> bool:
        return not self.accounts[name].restricted

    def _maybe_restrict(self, a: Account, hazard: float, day: int) -> None:
        if not a.restricted and self.rng.random() < hazard:
            a.restricted = True
            a.restricted_day = day

    def record_arb(self, name: str, day: int) -> None:
        a = self.accounts[name]
        a.arbs += 1
        self._maybe_restrict(a, self.config.hazard_per_arb, day)

    def record_signup(self, name: str, day: int) -> None:
        a = self.accounts[name]
        a.signup_done = True
        self._maybe_restrict(a, self.config.hazard_per_signup, day)

    def record_reload(self, name: str, day: int) -> None:
        a = self.accounts[name]
        a.reloads += 1
        self._maybe_restrict(a, self.config.hazard_per_reload, day)

    @property
    def restricted_count(self) -> int:
        return sum(a.restricted for a in self.accounts.values())
