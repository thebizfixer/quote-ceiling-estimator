import requests
from datetime import datetime
import uuid

BASE_URL = "http://localhost:8000"
TIMEOUT = 30


def test_post_run_record_allows_zero_quote_and_absorbs_actual_credits():
    # Step 1: Reset state before test
    reset_response = requests.post(f"{BASE_URL}/reset", timeout=TIMEOUT)
    assert reset_response.status_code == 200
    assert reset_response.json() == {"status": "ok"}

    run_id = f"test-zero-quote-{uuid.uuid4()}"
    payload = {
        "run_id": run_id,
        "quote_credits": 0.0,
        "actual_credits": 10.0,
        "sale_usd_per_credit": 0.01,
    }

    try:
        # Step 2: POST /run/record with quote_credits=0 and actual_credits>0
        response = requests.post(f"{BASE_URL}/run/record", json=payload, timeout=TIMEOUT)
        assert response.status_code == 200

        resp_json = response.json()
        assert resp_json.get("inserted") is True, "Expected inserted to be True on first submission"
        entry = resp_json.get("entry")
        assert entry is not None, "Response entry must not be null"

        # Validate fields in entry
        assert entry["run_id"] == run_id
        # Round to 4 decimals as per contract
        assert float(f"{entry['quoted_credits']:.4f}") == 0.0
        assert float(f"{entry['actual_credits']:.4f}") == 10.0
        assert float(f"{entry['billed_credits']:.4f}") == 0.0
        assert float(f"{entry['platform_absorbed_credits']:.4f}") == 10.0

        # platform_absorbed_usd == platform_absorbed_credits * sale_usd_per_credit
        expected_platform_absorbed_usd = round(10.0 * 0.01, 4)
        assert abs(entry["platform_absorbed_usd"] - expected_platform_absorbed_usd) < 1e-6

        # billed_credits * sale_usd_per_credit == sale_basis_usd (billed is zero, so sale_basis_usd should be zero)
        assert abs(entry["sale_basis_usd"] - 0.0) < 1e-6

        # enforced true since actual_credits > quoted_credits (0)
        assert entry["enforced"] is True

        # recorded_at is ISO-8601 string, parse to check validity
        try:
            datetime.fromisoformat(entry["recorded_at"].replace("Z", "+00:00"))
        except Exception as e:
            assert False, f"Invalid recorded_at timestamp format: {entry['recorded_at']}"

    finally:
        # Cleanup: attempt to delete the run record if such endpoint existed (not specified)
        # No delete endpoint defined in PRD, so no cleanup code here.
        pass


test_post_run_record_allows_zero_quote_and_absorbs_actual_credits()