import requests
import uuid
from datetime import datetime

BASE_URL = "http://localhost:8000"
TIMEOUT = 30


def test_post_run_record_inserts_and_enforces_quote_ceiling_on_first_submission():
    # Reset state before test
    reset_resp = requests.post(f"{BASE_URL}/reset", timeout=TIMEOUT)
    assert reset_resp.status_code == 200
    assert reset_resp.json() == {"status": "ok"}

    run_id = f"test-run-{uuid.uuid4()}"
    quote_credits = 5.0
    actual_credits = 8.0  # actual > quoted to trigger enforcement
    sale_usd_per_credit = 0.0125

    payload = {
        "run_id": run_id,
        "quote_credits": quote_credits,
        "actual_credits": actual_credits,
        "sale_usd_per_credit": sale_usd_per_credit,
    }

    resp = requests.post(f"{BASE_URL}/run/record", json=payload, timeout=TIMEOUT)
    try:
        assert resp.status_code == 200
        body = resp.json()
        assert isinstance(body, dict)
        # inserted should be True for first submission
        assert body.get("inserted") is True
        entry = body.get("entry")
        assert isinstance(entry, dict)

        # Validate fields in entry
        assert entry.get("run_id") == run_id

        # Rounded to 4 decimals
        assert abs(entry.get("quoted_credits") - round(quote_credits, 4)) < 1e-8
        assert abs(entry.get("actual_credits") - round(actual_credits, 4)) < 1e-8

        # billed_credits = min(quote_credits, actual_credits)
        billed_expected = min(quote_credits, actual_credits)
        assert abs(entry.get("billed_credits") - round(billed_expected, 4)) < 1e-8

        # platform_absorbed_credits = max(0, actual_credits - quote_credits)
        absorbed_expected = max(0.0, actual_credits - quote_credits)
        assert abs(entry.get("platform_absorbed_credits") - round(absorbed_expected, 4)) < 1e-8

        # platform_absorbed_usd = absorbed * sale_usd_per_credit (rounded 4 decimals)
        platform_absorbed_usd_expected = round(absorbed_expected * sale_usd_per_credit, 4)
        assert abs(entry.get("platform_absorbed_usd") - platform_absorbed_usd_expected) < 1e-8

        # sale_basis_usd = billed * sale_usd_per_credit (rounded 4 decimals)
        sale_basis_usd_expected = round(billed_expected * sale_usd_per_credit, 4)
        assert abs(entry.get("sale_basis_usd") - sale_basis_usd_expected) < 1e-8

        # enforced is true iff actual_credits > quoted_credits
        assert entry.get("enforced") is (actual_credits > quote_credits)

        # recorded_at should be ISO-8601 datetime string, parse to confirm
        recorded_at = entry.get("recorded_at")
        assert isinstance(recorded_at, str)
        # Try to parse datetime, accept UTC 'Z'
        try:
            if recorded_at.endswith("Z"):
                datetime.fromisoformat(recorded_at[:-1])
            else:
                datetime.fromisoformat(recorded_at)
        except Exception:
            assert False, "recorded_at is not valid ISO-8601 datetime"

    finally:
        # Clean up by deleting the run record if possible - but PRD has no DELETE endpoint, so skip cleanup
        # No direct delete endpoint, so no cleanup beyond reset at start
        pass


test_post_run_record_inserts_and_enforces_quote_ceiling_on_first_submission()