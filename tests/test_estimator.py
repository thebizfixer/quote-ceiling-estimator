"""Tests for the pre-run estimator."""

from __future__ import annotations

from datetime import datetime

import pytest

from estimator_pkg.estimator import (
    BASELINE_STATS_VERSION,
    estimate_snapshot_pipeline,
    resolve_budget_headroom,
)


class TestBudgetHeadroom:
    def test_known_tier(self) -> None:
        assert resolve_budget_headroom("Curious") == 1.5
        assert resolve_budget_headroom("Investigator") == 1.0
        assert resolve_budget_headroom("Researcher") == 1.5

    def test_unknown_tier_defaults_to_one_and_a_half(self) -> None:
        assert resolve_budget_headroom("Enterprise-XL") == 1.5
        assert resolve_budget_headroom(None) == 1.5


class TestEstimateDeterminism:
    def test_same_inputs_same_output(self, frozen_now: datetime) -> None:
        kwargs = {
            "target_population_size": 25,
            "channels": [{"slug": "news", "category": "news"}],
            "custom_url_count": 0,
            "tier_name": "Investigator",
            "tier_steps_per_agent": 20,
            "tier_step_rate_usd": 0.015,
            "computed_at": frozen_now,
        }
        a = estimate_snapshot_pipeline(**kwargs)
        b = estimate_snapshot_pipeline(**kwargs)
        assert a.model_dump() == b.model_dump()


class TestEstimatePipelineRouting:
    def test_news_routes_to_search_fetch(self, frozen_now: datetime) -> None:
        est = estimate_snapshot_pipeline(
            target_population_size=10,
            channels=[{"slug": "wsj", "category": "news"}],
            custom_url_count=0,
            tier_name="Investigator",
            tier_steps_per_agent=20,
            tier_step_rate_usd=0.015,
            computed_at=frozen_now,
        )
        assert all(p.pipeline == "search_fetch" for p in est.per_agent)

    def test_unknown_category_routes_to_agent(self, frozen_now: datetime) -> None:
        est = estimate_snapshot_pipeline(
            target_population_size=10,
            channels=[{"slug": "forum", "category": "community"}],
            custom_url_count=0,
            tier_name="Investigator",
            tier_steps_per_agent=20,
            tier_step_rate_usd=0.015,
            computed_at=frozen_now,
        )
        assert all(p.pipeline == "agent" for p in est.per_agent)


class TestSaleRateOverride:
    def test_sale_rate_overrides_list_rate(self, frozen_now: datetime) -> None:
        list_rate = estimate_snapshot_pipeline(
            target_population_size=10,
            channels=[{"slug": "wsj", "category": "news"}],
            custom_url_count=0,
            tier_name="Researcher",
            tier_steps_per_agent=30,
            tier_step_rate_usd=0.015,
            computed_at=frozen_now,
        )
        sale_rate = estimate_snapshot_pipeline(
            target_population_size=10,
            channels=[{"slug": "wsj", "category": "news"}],
            custom_url_count=0,
            tier_name="Researcher",
            tier_steps_per_agent=30,
            tier_step_rate_usd=0.015,
            sale_usd_per_credit=0.0125,
            computed_at=frozen_now,
        )
        assert sale_rate.credits == list_rate.credits
        assert sale_rate.cost_usd != list_rate.cost_usd
        assert sale_rate.cost_usd == pytest.approx(sale_rate.credits * 0.0125)


class TestStatsFallback:
    def test_missing_stats_uses_baseline(self, frozen_now: datetime) -> None:
        est = estimate_snapshot_pipeline(
            target_population_size=5,
            channels=[{"slug": "wsj", "category": "news"}],
            custom_url_count=0,
            tier_name="Investigator",
            tier_steps_per_agent=20,
            tier_step_rate_usd=0.015,
            stats_docs=None,
            computed_at=frozen_now,
        )
        assert est.stats_version == BASELINE_STATS_VERSION

    def test_matching_bucket_seeds_p50(self, frozen_now: datetime) -> None:
        stats = [
            {
                "channel_category": "news",
                "pipeline_kind": "search_fetch",
                "target_size_bucket": "1-10",
                "tier": "Investigator",
                "p50_seconds": 1.8,
                "stats_version": "rolling_v1",
            }
        ]
        est = estimate_snapshot_pipeline(
            target_population_size=5,
            channels=[{"slug": "wsj", "category": "news"}],
            custom_url_count=0,
            tier_name="Investigator",
            tier_steps_per_agent=20,
            tier_step_rate_usd=0.015,
            stats_docs=stats,
            computed_at=frozen_now,
        )
        assert est.stats_version == "rolling_v1"
        assert est.per_agent[0].p50_seconds == 1.8
