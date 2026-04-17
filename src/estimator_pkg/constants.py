"""Public constants for the quote-ceiling estimator.

Extracted from the production estimator's external config so the core
`estimator.py` module has no dependency on the originating orchestrator.

All values are public — no vendor contract rates, no proprietary magic numbers.
`PAYG_USD_PER_CREDIT` is the generic pay-as-you-go rate for a single agent
step; tune for your own AI agent API provider.
"""

from __future__ import annotations

# ---------------------------------------------------------------------------
# Orchestrator dispatch math (ceiling on agent parallelism)
# ---------------------------------------------------------------------------
# BROWSER_SLOTS: concurrent browser sessions the orchestrator can hold
# open. Production extraction tuned at 2 for a proof-of-concept deployment;
# tier-aware deployments may scale this per paid tier.
BROWSER_SLOTS = 2

# MAX_WAVES: retry budget — how many sequential dispatch batches the
# orchestrator will attempt before giving up on unmet target population.
MAX_WAVES = 3

# MIN_TARGET_PER_AGENT: floor on samples requested per dispatched agent.
# Combines with BROWSER_SLOTS to derive the max agent count per run.
MIN_TARGET_PER_AGENT = 3

# ---------------------------------------------------------------------------
# Step-cost pricing (USD per agent step / credit)
# ---------------------------------------------------------------------------
# PAYG_USD_PER_CREDIT: the pay-as-you-go retail rate for one agent step.
# Used to convert `platform_absorbed_credits` -> `platform_absorbed_usd`
# for ASC 606 accrual against the platform balance sheet.
PAYG_USD_PER_CREDIT = 0.015

# PARTNER_USD_PER_CREDIT: wholesale/partner rate the platform actually
# pays the upstream API vendor. Used for margin analysis, not billing.
PARTNER_USD_PER_CREDIT = 0.009

# ---------------------------------------------------------------------------
# Pipeline routing
# ---------------------------------------------------------------------------
# SEARCH_FETCH_CATEGORIES: channel categories that route to the lightweight
# Search->Fetch pipeline (~5 credits per run) instead of the full-agent
# pipeline (~20 credits per run per tier default).
SEARCH_FETCH_CATEGORIES = frozenset(
    ("editorial", "news", "articles", "academic", "research")
)

CREDITS_SEARCH_FETCH_PER_RUN = 5
CREDITS_AGENT_PER_RUN_DEFAULT = 20

# Batch size used by the population estimator when splitting samples across
# multiple Fetch waves for a single agent.
ESTIMATE_POPULATION_BATCH_SIZE = 25

# ---------------------------------------------------------------------------
# Public demo tier configs — replace with your own billing plans
# ---------------------------------------------------------------------------
# These are illustrative values for the FastAPI demo and tests. Real
# deployments should source tier definitions from their billing provider
# (subscription metadata on the payment gateway, an internal config DB, etc).
#
# Schema:
#   credits_per_cycle: int        # included credits per billing cycle
#   sale_price_usd_monthly: float # subscriber-paid monthly price
#   steps_per_agent: int          # default step budget per dispatched agent
TIER_CONFIGS: dict[str, dict[str, float | int]] = {
    "Curious": {
        "credits_per_cycle": 100,
        "sale_price_usd_monthly": 0.0,
        "steps_per_agent": 20,
    },
    "Investigator": {
        "credits_per_cycle": 2_000,
        "sale_price_usd_monthly": 25.0,
        "steps_per_agent": 20,
    },
    "Researcher": {
        "credits_per_cycle": 20_000,
        "sale_price_usd_monthly": 250.0,
        "steps_per_agent": 30,
    },
    "Institutional": {
        "credits_per_cycle": 200_000,
        "sale_price_usd_monthly": 2_500.0,
        "steps_per_agent": 50,
    },
}

# Budget headroom multiplier: how much slack over the quoted ceiling the
# default budget cap allows. Tighter on entry tiers (no overage appetite),
# looser on higher tiers that expect to exceed quote occasionally.
BUDGET_HEADROOM_BY_TIER: dict[str, float] = {
    "Curious": 1.5,
    "Investigator": 1.0,
    "Researcher": 1.5,
    "Institutional": 1.5,
}
