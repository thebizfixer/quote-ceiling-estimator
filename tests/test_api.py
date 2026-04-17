"""FastAPI demo API integration tests — mirrors TestSprite's HTTP surface."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

_APP_DIR = Path(__file__).resolve().parent.parent
if str(_APP_DIR) not in sys.path:
    sys.path.insert(0, str(_APP_DIR))

from app.main import app  # noqa: E402


@pytest.fixture
def client() -> TestClient:
    c = TestClient(app)
    c.post("/reset")
    return c


class TestHealth:
    def test_health_ok(self, client: TestClient) -> None:
        r = client.get("/health")
        assert r.status_code == 200
        body = r.json()
        assert body["status"] == "ok"
        assert body["version"] == "0.1.0"


class TestEstimate:
    def test_estimate_curious_small_target(self, client: TestClient) -> None:
        r = client.post(
            "/estimate",
            json={
                "target_population_size": 5,
                "channels": [{"slug": "wsj", "category": "news"}],
                "custom_url_count": 0,
                "tier_name": "Curious",
            },
        )
        assert r.status_code == 200
        body = r.json()
        assert body["credits"] > 0
        assert body["cost_usd"] >= 0
        assert body["tier_at_quote"] == "Curious"
        assert len(body["per_agent"]) >= 1

    def test_estimate_unknown_tier_rejected(self, client: TestClient) -> None:
        r = client.post(
            "/estimate",
            json={
                "target_population_size": 5,
                "channels": [],
                "custom_url_count": 0,
                "tier_name": "FreshmanIntern",
            },
        )
        assert r.status_code == 400
        assert r.json()["detail"] == "Unknown tier_name"
        assert "x-known-tiers" in {k.lower() for k in r.headers.keys()}

    def test_estimate_zero_target_rejected(self, client: TestClient) -> None:
        r = client.post(
            "/estimate",
            json={
                "target_population_size": 0,
                "channels": [],
                "custom_url_count": 0,
                "tier_name": "Curious",
            },
        )
        assert r.status_code == 422


class TestRecord:
    def test_ceiling_fires_on_overrun(self, client: TestClient) -> None:
        r = client.post(
            "/run/record",
            json={
                "run_id": "api-overrun-1",
                "quote_credits": 10.0,
                "actual_credits": 25.0,
                "sale_usd_per_credit": 0.015,
            },
        )
        assert r.status_code == 200
        body = r.json()
        assert body["inserted"] is True
        assert body["entry"]["billed_credits"] == 10.0
        assert body["entry"]["platform_absorbed_credits"] == 15.0
        assert body["entry"]["enforced"] is True

    def test_under_quote_bills_actual(self, client: TestClient) -> None:
        r = client.post(
            "/run/record",
            json={
                "run_id": "api-under-1",
                "quote_credits": 100.0,
                "actual_credits": 40.0,
                "sale_usd_per_credit": 0.015,
            },
        )
        body = r.json()
        assert body["entry"]["billed_credits"] == 40.0
        assert body["entry"]["platform_absorbed_credits"] == 0.0
        assert body["entry"]["enforced"] is False

    def test_retry_is_idempotent(self, client: TestClient) -> None:
        payload = {
            "run_id": "api-retry-1",
            "quote_credits": 10.0,
            "actual_credits": 25.0,
            "sale_usd_per_credit": 0.015,
        }
        first = client.post("/run/record", json=payload).json()
        second = client.post("/run/record", json=payload).json()
        assert first["inserted"] is True
        assert second["inserted"] is False
        assert second["entry"] is None

    def test_negative_credits_rejected(self, client: TestClient) -> None:
        r = client.post(
            "/run/record",
            json={
                "run_id": "api-neg-1",
                "quote_credits": -5.0,
                "actual_credits": 10.0,
                "sale_usd_per_credit": 0.015,
            },
        )
        assert r.status_code == 422


class TestEndToEnd:
    def test_estimate_then_record_at_quote(self, client: TestClient) -> None:
        q = client.post(
            "/estimate",
            json={
                "target_population_size": 10,
                "channels": [{"slug": "wsj", "category": "news"}],
                "custom_url_count": 0,
                "tier_name": "Researcher",
            },
        ).json()
        r = client.post(
            "/run/record",
            json={
                "run_id": "e2e-1",
                "quote_credits": q["credits"],
                "actual_credits": q["credits"],
                "sale_usd_per_credit": 0.0125,
            },
        ).json()
        assert r["inserted"] is True
        assert r["entry"]["enforced"] is False
        assert r["entry"]["billed_credits"] == q["credits"]
