"""ISO/IEC 27005-style risk scoring on a 5x5 likelihood x impact matrix.

    Risk value = Likelihood (1-5) x Impact (1-5)        -> 1..25

Residual risk model (documented so an auditor can reproduce it):
  * Preventive controls reduce LIKELIHOOD; detective and corrective controls
    reduce IMPACT.
  * Each control contributes by implementation status:
        Implemented = 1.0 level, Partially implemented = 0.5, Planned = 0.
  * Contributions are summed per dimension, rounded down, and capped at
    MAX_REDUCTION levels: no stack of controls makes a risk vanish.
  * Neither dimension drops below 1: residual risk is never zero.
"""
from __future__ import annotations

import math
from collections.abc import Iterable
from dataclasses import dataclass

SCALE = range(1, 6)
MAX_REDUCTION = 2

LIKELIHOOD_LABELS = {1: "Rare", 2: "Unlikely", 3: "Possible", 4: "Likely", 5: "Almost certain"}
IMPACT_LABELS = {1: "Negligible", 2: "Minor", 3: "Moderate", 4: "Major", 5: "Severe"}

STATUS_WEIGHT = {"Implemented": 1.0, "Partially implemented": 0.5, "Planned": 0.0}

# (upper bound inclusive, level). Risk appetite: High and above need treatment.
LEVELS = [(4, "Low"), (9, "Medium"), (16, "High"), (25, "Critical")]
LEVEL_COLOURS = {"Low": "#2e7d32", "Medium": "#f9a825", "High": "#ef6c00", "Critical": "#c62828"}
RISK_APPETITE = 9  # scores above this exceed appetite and must be treated


def _check(value: int, name: str) -> int:
    if value not in SCALE:
        raise ValueError(f"{name} must be an integer 1-5, got {value!r}")
    return value


def risk_value(likelihood: int, impact: int) -> int:
    """Return likelihood x impact after validating both are on the 1-5 scale."""
    return _check(likelihood, "likelihood") * _check(impact, "impact")


def risk_level(score: int) -> str:
    """Map a 1-25 score to Low / Medium / High / Critical."""
    if not 1 <= score <= 25:
        raise ValueError(f"score must be 1-25, got {score!r}")
    return next(level for bound, level in LEVELS if score <= bound)


@dataclass(frozen=True)
class AppliedControl:
    """A control as seen by the scoring model."""

    effect: str  # preventive | detective | corrective
    status: str  # Implemented | Partially implemented | Planned


@dataclass(frozen=True)
class RiskScore:
    """Inherent and residual scoring for one risk."""

    likelihood: int
    impact: int
    residual_likelihood: int
    residual_impact: int

    @property
    def inherent(self) -> int:
        """Inherent risk value (L x I)."""
        return self.likelihood * self.impact

    @property
    def residual(self) -> int:
        """Residual risk value after controls."""
        return self.residual_likelihood * self.residual_impact

    @property
    def inherent_level(self) -> str:
        """Band of the inherent value."""
        return risk_level(self.inherent)

    @property
    def residual_level(self) -> str:
        """Band of the residual value."""
        return risk_level(self.residual)

    @property
    def reduction_pct(self) -> float:
        """Percentage reduction from inherent to residual."""
        return round(100 * (self.inherent - self.residual) / self.inherent, 1)

    @property
    def within_appetite(self) -> bool:
        """True if residual is within risk appetite."""
        return self.residual <= RISK_APPETITE


def _reduction(controls: Iterable[AppliedControl], effects: set[str]) -> int:
    total = sum(STATUS_WEIGHT.get(c.status, 0.0) for c in controls if c.effect in effects)
    return min(MAX_REDUCTION, math.floor(total))


def score(likelihood: int, impact: int, controls: Iterable[AppliedControl] = ()) -> RiskScore:
    """Compute inherent and residual risk for a likelihood/impact pair and its controls."""
    risk_value(likelihood, impact)  # validates
    controls = list(controls)
    res_l = max(1, likelihood - _reduction(controls, {"preventive"}))
    res_i = max(1, impact - _reduction(controls, {"detective", "corrective"}))
    return RiskScore(likelihood, impact, res_l, res_i)
