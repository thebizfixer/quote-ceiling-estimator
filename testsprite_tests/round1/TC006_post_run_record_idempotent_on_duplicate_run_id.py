import requests

BASE_URL = "http://localhost:8000"
TIMEOUT = 30

def test_post_run_record_idempotent_on_duplicate_run_id():
    record_url = f"{BASE_URL}/run/record"
    headers = {"Content-Type": "application/json"}
    run_id = "idempotent-demo-run"
    payload = {
        "run_id": run_id,
        "quote_credits": 5.0,
        "actual_credits": 15.0,
        "sale_usd_per_credit": 0.0125
    }

    # First POST to insert a new run record
    resp1 = requests.post(record_url, json=payload, headers=headers, timeout=TIMEOUT)
    assert resp1.status_code == 200, f"First POST /run/record failed: {resp1.text}"
    resp1_json = resp1.json()
    assert resp1_json.get("inserted") is True
    entry = resp1_json.get("entry")
    assert entry is not None
    assert entry.get("run_id") == run_id

    # Assert required numeric fields are present and not None
    assert entry.get("quoted_credits") is not None
    assert entry.get("actual_credits") is not None
    assert entry.get("sale_usd_per_credit") is not None
    assert entry.get("billed_credits") is not None
    assert entry.get("platform_absorbed_credits") is not None

    assert abs(entry.get("quoted_credits") - payload["quote_credits"]) < 1e-9
    assert abs(entry.get("actual_credits") - payload["actual_credits"]) < 1e-9
    assert abs(entry.get("sale_usd_per_credit") - payload["sale_usd_per_credit"]) < 1e-9
    assert entry.get("enforced") is True

    # Verify billed_credits <= quoted_credits
    assert entry.get("billed_credits") <= entry.get("quoted_credits")

    # Verify double-entry accounting: billed + absorbed == actual (floating tolerance)
    billed = entry.get("billed_credits")
    absorbed = entry.get("platform_absorbed_credits")
    actual = entry.get("actual_credits")
    assert abs((billed + absorbed) - actual) < 1e-9

    # Second POST with the same run_id to check idempotency
    resp2 = requests.post(record_url, json=payload, headers=headers, timeout=TIMEOUT)
    assert resp2.status_code == 200, f"Second POST /run/record failed: {resp2.text}"
    resp2_json = resp2.json()
    assert resp2_json.get("inserted") is False
    assert resp2_json.get("entry") is None

test_post_run_record_idempotent_on_duplicate_run_id()
