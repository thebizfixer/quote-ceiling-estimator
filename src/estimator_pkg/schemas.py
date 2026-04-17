"""Pydantic v2 contracts for the quote-ceiling estimator.

These models define:
  * ``SnapshotEstimate`` — the server-authoritative quote (the billing ceiling)
  * ``SnapshotPerAgentEstimate`` — per-agent projection included in the quote
  * ``RunHistoryEntry`` — the ledger-style record written when a run completes,
    carrying the billed/absorbed split that proves the three invariants
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class SnapshotPerAgentEstimate(BaseModel):
    """Per-agent projection written alongside the snapshot estimate.

    One entry per dispatched agent (channel). Consumers read ``p50_seconds``
    to derive runtime deadlines and ``credits`` to sum into the snapshot-level
    quoted ceiling.
    """

    model_config = ConfigDict(extra="allow")

    agent_id: int
    channel: str
    pipeline: Literal["agent", "search_fetch", "curious_agent_fetch"]
    target_size: int
    p50_seconds: float = Field(ge=0.0)
    credits: float = Field(ge=0.0)


class SnapshotEstimate(BaseModel):
    """The server-authoritative quote — a binding contract for billing.

    When ``enforce_quote_ceiling`` is ON at run time:
      * ``credits`` is the hard ceiling on ``billed_credits``
      * any usage above ``credits`` accrues to ``platform_absorbed_credits``
      * the subscriber is never billed above ``cost_usd``

    Fields
    ------
    credits
        Billing ceiling in agent credits. The contractual maximum.
    cost_usd
        Subscriber-facing dollar estimate (sales-price basis at the
        subscriber's tier).
    pipeline_seconds
        Wall-clock estimate = max per-agent p50 seconds × dispatch waves.
    per_agent
        Per-agent projections that composed the aggregate quote.
    parallel_gather_priced_in
        Whether the quote assumed parallel Search->Fetch gathering.
    tier_at_quote
        Billing tier name captured when the estimate was computed
        (frozen so tier changes mid-cycle can't invalidate a live quote).
    stats_version
        Which ``runtime_stats`` bucket seeded the estimate. ``"baseline_v1"``
        when falling back to initial seed values.
    computed_at
        UTC timestamp when the quote was computed. Always pass a fixed
        value in tests for determinism.
    """

    model_config = ConfigDict(extra="allow")

    version: Literal["v1"] = "v1"
    credits: float = Field(ge=0.0)
    cost_usd: float = Field(ge=0.0)
    pipeline_seconds: float = Field(ge=0.0)
    per_agent: list[SnapshotPerAgentEstimate] = Field(default_factory=list)
    parallel_gather_priced_in: bool = False
    tier_at_quote: str
    stats_version: str | None = None
    computed_at: datetime


class RunHistoryEntry(BaseModel):
    """A single run's billing record — the double-entry ledger line.

    Invariant (asserted in ``billing.apply_quote_ceiling``):

        billed_credits + platform_absorbed_credits == actual_credits

    When the ceiling fires (``actual_credits > quoted_credits``):
      * ``billed_credits = quoted_credits``
      * ``platform_absorbed_credits = actual_credits - quoted_credits``

    Otherwise:
      * ``billed_credits = actual_credits``
      * ``platform_absorbed_credits = 0``
    """

    model_config = ConfigDict(extra="allow")

    run_id: str
    quoted_credits: float = Field(ge=0.0)
    actual_credits: float = Field(ge=0.0)
    billed_credits: float = Field(ge=0.0)
    platform_absorbed_credits: float = Field(ge=0.0)
    platform_absorbed_usd: float = Field(ge=0.0)
    sale_basis_usd: float = Field(ge=0.0)
    enforced: bool = False
    recorded_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC)
    )
