"""Tests for ``billing.apply_quote_ceiling`` — the three invariants.

These tests prove the core contract of the library:
  1. Double-entry : billed + absorbed == actual
  2. Ceiling      : billed <= quote
  3. Idempotency  : retry on same run_id is a no-op
"""

from __future__ import annotations

import pytest

from estimator_pkg.billing import apply_quote_ceiling


class TestCeilingFires:
    def test_overrun_capped_at_quote(self, fresh_seen: set[str]) -> None:
        entry, inserted = apply_quote_ceiling(
            quote_credits=100.0,
            actual_credits=150.0,
            run_id="r1",
            seen=fresh_seen,
            sale_usd_per_credit=0.01,
        )
        assert inserted is True
        assert entry is not None
        assert entry.billed_credits == 100.0
        assert entry.platform_absorbed_credits == 50.0
        assert entry.enforced is True

    def test_overrun_absorbs_to_usd(self, fresh_seen: set[str]) -> None:
        entry, _ = apply_quote_ceiling(
            quote_credits=100.0,
            actual_credits=150.0,
            run_id="r2",
            seen=fresh_seen,
            sale_usd_per_credit=0.015,
        )
        assert entry is not None
        assert entry.platform_absorbed_usd == pytest.approx(0.75)
        assert entry.sale_basis_usd == pytest.approx(1.50)


class TestCeilingInert:
    def test_under_quote_bills_actual(self, fresh_seen: set[str]) -> None:
        entry, _ = apply_quote_ceiling(
            quote_credits=100.0,
            actual_credits=80.0,
            run_id="r3",
            seen=fresh_seen,
            sale_usd_per_credit=0.01,
        )
        assert entry is not None
        assert entry.billed_credits == 80.0
        assert entry.platform_absorbed_credits == 0.0
        assert entry.enforced is False

    def test_exactly_at_quote(self, fresh_seen: set[str]) -> None:
        entry, _ = apply_quote_ceiling(
            quote_credits=100.0,
            actual_credits=100.0,
            run_id="r4",
            seen=fresh_seen,
            sale_usd_per_credit=0.01,
        )
        assert entry is not None
        assert entry.billed_credits == 100.0
        assert entry.platform_absorbed_credits == 0.0
        assert entry.enforced is False


class TestDoubleEntryInvariant:
    @pytest.mark.parametrize(
        ("quote", "actual"),
        [
            (0.0, 0.0),
            (0.0, 10.0),
            (10.0, 0.0),
            (100.0, 99.9),
            (100.0, 100.0),
            (100.0, 100.01),
            (1_000_000.0, 999_999.99),
            (0.0001, 0.0002),
        ],
    )
    def test_billed_plus_absorbed_equals_actual(
        self, quote: float, actual: float, fresh_seen: set[str]
    ) -> None:
        entry, _ = apply_quote_ceiling(
            quote_credits=quote,
            actual_credits=actual,
            run_id=f"dbl-{quote}-{actual}",
            seen=fresh_seen,
            sale_usd_per_credit=0.01,
        )
        assert entry is not None
        assert round(
            entry.billed_credits + entry.platform_absorbed_credits, 6
        ) == round(actual, 6)


class TestIdempotency:
    def test_retry_returns_none_without_double_billing(
        self, fresh_seen: set[str]
    ) -> None:
        entry1, inserted1 = apply_quote_ceiling(
            quote_credits=100.0,
            actual_credits=150.0,
            run_id="retry-1",
            seen=fresh_seen,
            sale_usd_per_credit=0.01,
        )
        assert inserted1 is True
        assert entry1 is not None

        entry2, inserted2 = apply_quote_ceiling(
            quote_credits=100.0,
            actual_credits=150.0,
            run_id="retry-1",
            seen=fresh_seen,
            sale_usd_per_credit=0.01,
        )
        assert inserted2 is False
        assert entry2 is None

    def test_distinct_run_ids_both_inserted(self, fresh_seen: set[str]) -> None:
        _, ins_a = apply_quote_ceiling(
            quote_credits=100.0,
            actual_credits=150.0,
            run_id="a",
            seen=fresh_seen,
            sale_usd_per_credit=0.01,
        )
        _, ins_b = apply_quote_ceiling(
            quote_credits=100.0,
            actual_credits=150.0,
            run_id="b",
            seen=fresh_seen,
            sale_usd_per_credit=0.01,
        )
        assert ins_a is True
        assert ins_b is True
        assert fresh_seen == {"a", "b"}


class TestInputValidation:
    def test_negative_quote_rejected(self, fresh_seen: set[str]) -> None:
        with pytest.raises(ValueError, match="quote_credits"):
            apply_quote_ceiling(
                quote_credits=-1.0,
                actual_credits=10.0,
                run_id="neg-q",
                seen=fresh_seen,
                sale_usd_per_credit=0.01,
            )

    def test_negative_actual_rejected(self, fresh_seen: set[str]) -> None:
        with pytest.raises(ValueError, match="actual_credits"):
            apply_quote_ceiling(
                quote_credits=10.0,
                actual_credits=-1.0,
                run_id="neg-a",
                seen=fresh_seen,
                sale_usd_per_credit=0.01,
            )

    def test_negative_rate_rejected(self, fresh_seen: set[str]) -> None:
        with pytest.raises(ValueError, match="sale_usd_per_credit"):
            apply_quote_ceiling(
                quote_credits=10.0,
                actual_credits=10.0,
                run_id="neg-r",
                seen=fresh_seen,
                sale_usd_per_credit=-0.01,
            )

    def test_empty_run_id_rejected(self, fresh_seen: set[str]) -> None:
        with pytest.raises(ValueError, match="run_id"):
            apply_quote_ceiling(
                quote_credits=10.0,
                actual_credits=10.0,
                run_id="",
                seen=fresh_seen,
                sale_usd_per_credit=0.01,
            )
