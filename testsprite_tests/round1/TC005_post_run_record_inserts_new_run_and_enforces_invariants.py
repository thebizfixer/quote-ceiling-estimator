import requests

base_url = "http://localhost:8000"
timeout = 30


def test_post_run_record_inserts_new_run_and_enforces_invariants():
    # Reset idempotency and quote caches before test as per instructions
    reset_response = requests.post(f"{base_url}/reset", timeout=timeout)
    assert reset_response.status_code == 200

    run_id = "test-run-001"
    payload = {
        "run_id": run_id,
        "quote_credits": 5.0,
        "actual_credits": 15.0,
        "sale_usd_per_credit": 0.0125,
    }

    # Post run record
    response = requests.post(f"{base_url}/run/record", json=payload, timeout=timeout)
    assert response.status_code == 200, f"Unexpected status code {response.status_code}"
    data = response.json()

    # Assert the inserted flag is True for new record
    assert data.get("inserted") is True

    entry = data.get("entry")
    assert entry is not None, "Entry must be present for inserted record"
    assert entry.get("run_id") == run_id

    # Assert required numeric fields are present and not None
    required_numeric_fields = ["quoted_credits", "actual_credits", "billed_credits", "platform_absorbed_credits", "platform_absorbed_usd", "sale_usd_per_credit"]
    for field in required_numeric_fields:
        assert entry.get(field) is not None, f"{field} must be present and not None"

    assert abs(entry.get("quoted_credits") - payload["quote_credits"]) < 1e-9
    assert abs(entry.get("actual_credits") - payload["actual_credits"]) < 1e-9

    billed_credits = entry.get("billed_credits")
    platform_absorbed_credits = entry.get("platform_absorbed_credits")

    # Verify billing invariants:
    # billed + absorbed == actual (allow minor float precision tolerance)
    assert abs((billed_credits + platform_absorbed_credits) - payload["actual_credits"]) < 1e-9, \
        "Invariant failed: billed + absorbed should equal actual_credits"

    # billed <= quoted
    assert billed_credits <= payload["quote_credits"] + 1e-9, \
        "Invariant failed: billed_credits must be less than or equal to quote_credits"

    # platform_absorbed_usd should equal platform_absorbed_credits * sale_usd_per_credit (allow float tolerance)
    platform_absorbed_usd = entry.get("platform_absorbed_usd")
    expected_absorbed_usd = platform_absorbed_credits * payload["sale_usd_per_credit"]
    assert abs(platform_absorbed_usd - expected_absorbed_usd) < 1e-9, \
        "platform_absorbed_usd does not match credits * sale_usd_per_credit"

    # enforced flag should be true
    assert entry.get("enforced") is True

    # sale_usd_per_credit matches input
    assert abs(entry.get("sale_usd_per_credit") - payload["sale_usd_per_credit"]) < 1e-9


test_post_run_record_inserts_new_run_and_enforces_invariants()