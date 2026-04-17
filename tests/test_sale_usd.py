"""Tests for the sales-price $/credit resolver."""

from __future__ import annotations

import pytest

from estimator_pkg.constants import PAYG_USD_PER_CREDIT
from estimator_pkg.sale_usd import (
    sale_usd_per_credit,
    sale_usd_per_credit_from_limits,
)


class TestSaleUsdPerCredit:
    def test_happy_path(self) -> None:
        rate = sale_usd_per_credit(
            tier_name="Researcher",
            credits_per_cycle=20_000,
            sale_price_usd_monthly=250.0,
        )
        assert rate == pytest.approx(250.0 / 20_000, abs=1e-6)

    def test_free_tier_falls_back_to_payg(self) -> None:
        rate = sale_usd_per_credit(
            tier_name="Curious",
            credits_per_cycle=100,
            sale_price_usd_monthly=0.0,
        )
        assert rate == PAYG_USD_PER_CREDIT

    def test_zero_credits_falls_back(self) -> None:
        rate = sale_usd_per_credit(
            tier_name="Broken",
            credits_per_cycle=0,
            sale_price_usd_monthly=100.0,
        )
        assert rate == PAYG_USD_PER_CREDIT


class TestFromLimits:
    def test_dict_input(self) -> None:
        rate = sale_usd_per_credit_from_limits(
            {
                "tier_name": "Investigator",
                "credits_per_cycle": 2_000,
                "sale_price_usd_monthly": 25.0,
            }
        )
        assert rate == pytest.approx(25.0 / 2_000, abs=1e-6)

    def test_object_input(self) -> None:
        class Limits:
            tier_name = "Investigator"
            credits_per_cycle = 2_000
            sale_price_usd_monthly = 25.0

        rate = sale_usd_per_credit_from_limits(Limits())
        assert rate == pytest.approx(25.0 / 2_000, abs=1e-6)
