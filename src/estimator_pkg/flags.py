"""Phase-gated feature flags for the quote-ceiling rollout.

Three-phase rollout (see ``docs/BILLING_CONTROLS.md``):

Phase 0 — shadow mode (default)
    All flags off. Estimator computes quotes and persists them on the
    snapshot, but no runtime decision consumes them. Safe to ship.

Phase 1 — deadline enforcement
    ``estimator_drive_deadline = True``. The orchestrator uses
    ``pipeline_seconds × 1.05`` as the hard wall-clock ceiling.

Phase 2 — billing enforcement
    ``estimator_enforce_quote_ceiling = True`` and
    ``estimator_absorb_variance = True``. Billing is capped at
    ``quote.credits``; overruns accrue to ``platform_absorbed_credits``
    and ``platform_absorbed_usd`` on the platform balance sheet.

Tests should toggle these per-case, not globally.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class FeatureFlags:
    estimator_drive_deadline: bool = False
    estimator_absorb_variance: bool = False
    estimator_enforce_quote_ceiling: bool = False
    fast_mode_deadline_source: str = "legacy"


DEFAULT_FLAGS = FeatureFlags()


def phase_two_flags() -> FeatureFlags:
    """Return flags with full enforcement enabled."""
    return FeatureFlags(
        estimator_drive_deadline=True,
        estimator_absorb_variance=True,
        estimator_enforce_quote_ceiling=True,
        fast_mode_deadline_source="estimator",
    )
