"""Edge cases surfaced by TestSprite Round 1 triage.

Each test here corresponds to a risk row in
``testsprite_tests/round1/testsprite-mcp-test-report.md`` — covering float
precision, large-target boundaries, malformed JSON, zero-quote absorption,
concurrency on ``_SEEN``, and the stable unknown-tier error contract.

Keep these as pytest-only coverage so we own the contract before Round 2
retries the HTTP surface.
"""

from __future__ import annotations

import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

_APP_DIR = Path(__file__).resolve().parent.parent
if str(_APP_DIR) not in sys.path:
    sys.path.insert(0, str(_APP_DIR))

from app.main import app  # noqa: E402
from estimator_pkg.billing import apply_quote_ceiling  # noqa: E402


@pytest.fixture
def client() -> TestClient:
    c = TestClient(app)
    c.post("/reset")
    return c


class TestZeroQuoteIsValidAbsorption:
    """TC008 rebuttal: quote=0 with actual>0 is a legitimate absorption."""

    def test_zero_quote_absorbs_everything(self, client: TestClient) -> None:
        r = client.post(
            "/run/record",
            json={
                "run_id": "zero-quote-1",
                "quote_credits": 0.0,
                "actual_credits": 3.0,
                "sale_usd_per_credit": 0.0125,
            },
        )
        assert r.status_code == 200
        entry = r.json()["entry"]
        assert entry["billed_credits"] == 0.0
        assert entry["platform_absorbed_credits"] == 3.0
        assert entry["enforced"] is True

    def test_zero_quote_zero_actual_is_noop_entry(self, client: TestClient) -> None:
        r = client.post(
            "/run/record",
            json={
                "run_id": "zero-zero-1",
                "quote_credits": 0.0,
                "actual_credits": 0.0,
                "sale_usd_per_credit": 0.0125,
            },
        )
        entry = r.json()["entry"]
        assert entry["billed_credits"] == 0.0
        assert entry["platform_absorbed_credits"] == 0.0
        assert entry["enforced"] is False


class TestFloatPrecisionBoundary:
    """Double-entry invariant must survive sub-unit float drift."""

    def test_overrun_by_micro_amount(self) -> None:
        seen: set[str] = set()
        entry, inserted = apply_quote_ceiling(
            quote_credits=10.0,
            actual_credits=10.0 + 1e-7,
            run_id="micro-overrun",
            seen=seen,
            sale_usd_per_credit=0.015,
        )
        assert inserted is True
        assert entry is not None
        assert entry.billed_credits <= entry.quoted_credits
        # Sum to double-entry invariant within rounding tolerance.
        assert round(entry.billed_credits + entry.platform_absorbed_credits, 6) == round(
            entry.actual_credits, 6
        )

    def test_quote_equals_actual_exactly(self) -> None:
        seen: set[str] = set()
        entry, _ = apply_quote_ceiling(
            quote_credits=7.5,
            actual_credits=7.5,
            run_id="equal-exact",
            seen=seen,
            sale_usd_per_credit=0.01,
        )
        assert entry is not None
        assert entry.billed_credits == 7.5
        assert entry.platform_absorbed_credits == 0.0
        assert entry.enforced is False


class TestLargeTargetBoundary:
    def test_max_target_population(self, client: TestClient) -> None:
        r = client.post(
            "/estimate",
            json={
                "target_population_size": 100_000,
                "channels": [{"slug": "wsj", "category": "news"}],
                "custom_url_count": 0,
                "tier_name": "Institutional",
            },
        )
        assert r.status_code == 200
        body = r.json()
        assert body["credits"] > 0
        assert body["pipeline_seconds"] >= 0

    def test_over_max_rejected(self, client: TestClient) -> None:
        r = client.post(
            "/estimate",
            json={
                "target_population_size": 100_001,
                "channels": [],
                "custom_url_count": 0,
                "tier_name": "Curious",
            },
        )
        assert r.status_code == 422


class TestMalformedRequests:
    def test_non_json_body_rejected(self, client: TestClient) -> None:
        r = client.post(
            "/estimate",
            content=b"this is not json",
            headers={"Content-Type": "application/json"},
        )
        assert r.status_code == 422

    def test_wrong_content_type_with_json_rejected(self, client: TestClient) -> None:
        r = client.post(
            "/estimate",
            content=b'{"target_population_size": 5, "tier_name": "Curious"}',
            headers={"Content-Type": "text/plain"},
        )
        assert r.status_code in (415, 422)

    def test_extra_forbidden_field_on_estimate(self, client: TestClient) -> None:
        r = client.post(
            "/estimate",
            json={
                "target_population_size": 5,
                "channels": [],
                "custom_url_count": 0,
                "tier_name": "Curious",
                "rogue_field": "drop-me",
            },
        )
        assert r.status_code == 422

    def test_extra_forbidden_field_on_record(self, client: TestClient) -> None:
        r = client.post(
            "/run/record",
            json={
                "run_id": "extra-field-1",
                "quote_credits": 5.0,
                "actual_credits": 5.0,
                "sale_usd_per_credit": 0.01,
                "rogue_field": "drop-me",
            },
        )
        assert r.status_code == 422

    def test_run_id_over_max_length(self, client: TestClient) -> None:
        r = client.post(
            "/run/record",
            json={
                "run_id": "x" * 201,
                "quote_credits": 1.0,
                "actual_credits": 1.0,
                "sale_usd_per_credit": 0.01,
            },
        )
        assert r.status_code == 422

    def test_run_id_empty(self, client: TestClient) -> None:
        r = client.post(
            "/run/record",
            json={
                "run_id": "",
                "quote_credits": 1.0,
                "actual_credits": 1.0,
                "sale_usd_per_credit": 0.01,
            },
        )
        assert r.status_code == 422

    def test_sale_rate_over_cap(self, client: TestClient) -> None:
        r = client.post(
            "/run/record",
            json={
                "run_id": "cap-1",
                "quote_credits": 1.0,
                "actual_credits": 1.0,
                "sale_usd_per_credit": 10.0001,
            },
        )
        assert r.status_code == 422


class TestConcurrentIdempotency:
    """`_SEEN` is guarded by a lock; exactly one of N concurrent retries wins."""

    def test_exactly_one_insert_under_contention(self, client: TestClient) -> None:
        run_id = "concurrent-run-1"
        payload = {
            "run_id": run_id,
            "quote_credits": 5.0,
            "actual_credits": 12.0,
            "sale_usd_per_credit": 0.015,
        }

        barrier = threading.Barrier(8)

        def hit() -> bool:
            barrier.wait()
            return client.post("/run/record", json=payload).json()["inserted"]

        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(lambda _: hit(), range(8)))

        assert results.count(True) == 1, f"expected exactly one insert, got {results}"
        assert results.count(False) == 7


class TestUnknownTierContract:
    """The unknown-tier error surface is a stable contract."""

    def test_detail_is_stable_string(self, client: TestClient) -> None:
        r = client.post(
            "/estimate",
            json={
                "target_population_size": 5,
                "channels": [],
                "custom_url_count": 0,
                "tier_name": "NotATier",
            },
        )
        assert r.status_code == 400
        assert r.json()["detail"] == "Unknown tier_name"

    def test_known_tiers_header_present(self, client: TestClient) -> None:
        r = client.post(
            "/estimate",
            json={
                "target_population_size": 5,
                "channels": [],
                "custom_url_count": 0,
                "tier_name": "NotATier",
            },
        )
        headers_lower = {k.lower(): v for k, v in r.headers.items()}
        known = headers_lower.get("x-known-tiers", "")
        assert "Curious" in known
        assert "Researcher" in known
