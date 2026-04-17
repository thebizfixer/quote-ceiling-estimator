"""Server-authoritative snapshot estimator (``SnapshotEstimate`` subdoc).

Produces a deterministic, binding quote for an AI agent run given:

  * target population size (how many samples the caller wants)
  * channels (per-slot channel configs)
  * custom URL count (non-channel targets)
  * subscriber tier (frozen onto the quote as ``tier_at_quote``)
  * optional ``sale_usd_per_credit`` (subscriber's effective $/credit rate)
  * optional ``stats_docs`` (rolling p50 runtime buckets to seed the estimate)

Same inputs -> same estimate. Property tests lock this invariant.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from estimator_pkg.constants import (
    BROWSER_SLOTS,
    BUDGET_HEADROOM_BY_TIER,
    CREDITS_AGENT_PER_RUN_DEFAULT,
    CREDITS_SEARCH_FETCH_PER_RUN,
    ESTIMATE_POPULATION_BATCH_SIZE,
    MAX_WAVES,
    MIN_TARGET_PER_AGENT,
    PAYG_USD_PER_CREDIT,
    SEARCH_FETCH_CATEGORIES,
)
from estimator_pkg.schemas import SnapshotEstimate, SnapshotPerAgentEstimate

# ---------------------------------------------------------------------------
# Baseline seed — used when ``runtime_stats`` has no bucket for the
# (channel_category, pipeline_kind, target_size_bucket, tier) tuple.
# Derived from a known-good production run for a proof-of-concept deployment.
# ---------------------------------------------------------------------------
BASELINE_STATS_VERSION = "baseline_v1"
BASELINE_P50_SECONDS_BY_PIPELINE: dict[str, float] = {
    "search_fetch": 2.4,
    "curious_agent_fetch": 30.0,
    "agent": 120.0,
}


def resolve_budget_headroom(tier_name: str | None) -> float:
    """Return the default budget multiplier for the given tier."""
    return float(BUDGET_HEADROOM_BY_TIER.get((tier_name or "").strip(), 1.5))


def _pipeline_kind_for_category(category: str | None) -> str:
    """Route channel category -> pipeline kind used by the orchestrator."""
    cat = (category or "").strip().lower()
    if cat in SEARCH_FETCH_CATEGORIES:
        return "search_fetch"
    return "agent"


def _credits_for_pipeline(pipeline_kind: str, tier_steps_per_agent: int) -> int:
    if pipeline_kind == "search_fetch":
        return CREDITS_SEARCH_FETCH_PER_RUN
    return max(1, int(tier_steps_per_agent or CREDITS_AGENT_PER_RUN_DEFAULT))


def _dispatch_agents(target_size: int, channel_count: int) -> int:
    """Derive the dispatched-agent count from target size + channel fan-out.

    Cap = ``BROWSER_SLOTS * MAX_WAVES``; floors at one agent; respects channel fan-out.
    """
    t = max(1, int(target_size))
    max_by_target = max(1, t // max(1, MIN_TARGET_PER_AGENT))
    cap = BROWSER_SLOTS * MAX_WAVES
    max_agents = min(max_by_target, cap)
    return max(1, min(max(1, channel_count or 1), max_agents))


def _lookup_stats(
    stats_docs: list[dict[str, Any]] | None,
    channel_category: str,
    pipeline_kind: str,
    target_size_bucket: str,
    tier: str,
) -> tuple[float, str] | None:
    """Return ``(p50_seconds, stats_version)`` if a matching bucket exists."""
    if not stats_docs:
        return None
    for doc in stats_docs:
        if (
            doc.get("channel_category") == channel_category
            and doc.get("pipeline_kind") == pipeline_kind
            and doc.get("target_size_bucket") == target_size_bucket
            and doc.get("tier") == tier
        ):
            p50 = doc.get("p50_seconds")
            version = doc.get("stats_version") or "rolling_v1"
            if isinstance(p50, int | float) and p50 > 0:
                return (float(p50), str(version))
    return None


def _target_size_bucket(target_size: int) -> str:
    t = max(1, int(target_size))
    if t <= 10:
        return "1-10"
    if t <= 25:
        return "11-25"
    if t <= 100:
        return "26-100"
    return "100+"


def estimate_snapshot_pipeline(
    *,
    target_population_size: int,
    channels: list[dict[str, Any]] | None,
    custom_url_count: int,
    tier_name: str,
    tier_steps_per_agent: int,
    tier_step_rate_usd: float,
    sale_usd_per_credit: float | None = None,
    stats_docs: list[dict[str, Any]] | None = None,
    computed_at: datetime | None = None,
) -> SnapshotEstimate:
    """Build the ``SnapshotEstimate`` quote for one snapshot run.

    Parameters
    ----------
    target_population_size
        Number of samples the caller wants from this run (minimum 1).
    channels
        Optional list of ``{"slug": str, "category": str|None}`` dicts,
        one per targeted channel.
    custom_url_count
        Extra non-channel URL targets fanned out as additional agents.
    tier_name
        Subscriber's billing tier at quote time. Frozen onto the estimate.
    tier_steps_per_agent
        Default step budget per dispatched agent for this tier.
    tier_step_rate_usd
        List-price USD per credit. Used if ``sale_usd_per_credit`` is None.
    sale_usd_per_credit
        Subscriber's effective $/credit rate at their tier. Overrides
        ``tier_step_rate_usd`` when present and positive.
    stats_docs
        Optional rolling p50 documents to seed per-agent runtime estimates.
    computed_at
        UTC timestamp to freeze onto the quote. Pass a fixed value in tests
        for determinism; defaults to ``datetime.now(timezone.utc)``.

    Returns
    -------
    SnapshotEstimate
        The binding quote. ``.credits`` is the ceiling on ``billed_credits``;
        ``.cost_usd`` is the subscriber-facing dollar estimate.
    """
    tp = max(1, int(target_population_size or 1))
    ch_list = list(channels or [])
    channel_count = max(1, len(ch_list) + max(0, int(custom_url_count or 0)))
    dispatched = _dispatch_agents(tp, channel_count)
    samples_per_agent = -(-tp // dispatched)
    batches = max(1, -(-samples_per_agent // ESTIMATE_POPULATION_BATCH_SIZE))
    usd_per_credit = (
        float(sale_usd_per_credit)
        if sale_usd_per_credit is not None and sale_usd_per_credit > 0
        else float(tier_step_rate_usd or PAYG_USD_PER_CREDIT)
    )

    per_agent: list[SnapshotPerAgentEstimate] = []
    total_credits = 0.0
    max_p50 = 0.0
    chosen_stats_version: str | None = None

    for idx in range(dispatched):
        if idx < len(ch_list):
            ch = ch_list[idx]
            slug = str(ch.get("slug") or f"agent-{idx}")
            category = ch.get("category")
        elif idx < len(ch_list) + int(custom_url_count or 0):
            slug = f"custom-url-{idx - len(ch_list)}"
            category = "editorial"
        else:
            slug = f"agent-{idx}"
            category = None
        pipeline_kind = _pipeline_kind_for_category(category)
        credits_one = _credits_for_pipeline(pipeline_kind, tier_steps_per_agent)
        credits = float(credits_one * batches)
        total_credits += credits

        bucket = _target_size_bucket(samples_per_agent)
        hit = _lookup_stats(
            stats_docs,
            channel_category=(category or "").strip().lower() or "unknown",
            pipeline_kind=pipeline_kind,
            target_size_bucket=bucket,
            tier=tier_name,
        )
        if hit is None:
            p50 = BASELINE_P50_SECONDS_BY_PIPELINE.get(pipeline_kind, 60.0)
            version = BASELINE_STATS_VERSION
        else:
            p50, version = hit
        if chosen_stats_version is None or version != BASELINE_STATS_VERSION:
            chosen_stats_version = version
        max_p50 = max(max_p50, p50)

        per_agent.append(
            SnapshotPerAgentEstimate(
                agent_id=idx,
                channel=slug,
                pipeline=(
                    "search_fetch"
                    if pipeline_kind == "search_fetch"
                    else "agent"
                ),
                target_size=int(samples_per_agent),
                p50_seconds=round(p50, 3),
                credits=round(credits, 4),
            )
        )

    waves = max(1, -(-dispatched // max(1, BROWSER_SLOTS)))
    pipeline_seconds = round(max_p50 * waves, 3)
    cost_usd = round(total_credits * usd_per_credit, 4)
    parallel_gather_priced_in = any(
        p.pipeline == "search_fetch" and p.target_size >= MIN_TARGET_PER_AGENT * 2
        for p in per_agent
    )

    return SnapshotEstimate(
        version="v1",
        credits=round(total_credits, 4),
        cost_usd=cost_usd,
        pipeline_seconds=pipeline_seconds,
        per_agent=per_agent,
        parallel_gather_priced_in=parallel_gather_priced_in,
        tier_at_quote=str(tier_name or "Curious"),
        stats_version=chosen_stats_version or BASELINE_STATS_VERSION,
        computed_at=computed_at or datetime.now(UTC),
    )
