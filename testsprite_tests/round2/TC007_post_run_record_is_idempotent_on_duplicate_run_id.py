import requests
import uuid

BASE_URL = "http://localhost:8000"
TIMEOUT = 30

def test_post_run_record_is_idempotent_on_duplicate_run_id():
    reset_url = f"{BASE_URL}/reset"
    run_record_url = f"{BASE_URL}/run/record"
    headers = {"Content-Type": "application/json"}

    # Reset state before test
    reset_resp = requests.post(reset_url, timeout=TIMEOUT)
    assert reset_resp.status_code == 200
    assert reset_resp.json() == {"status": "ok"}

    # Prepare data for first POST to create a new run record
    run_id = f"idempotent-test-{uuid.uuid4()}"
    payload = {
        "run_id": run_id,
        "quote_credits": 10.0,
        "actual_credits": 5.0,
        "sale_usd_per_credit": 0.05
    }

    # First POST should insert record
    resp1 = requests.post(run_record_url, json=payload, headers=headers, timeout=TIMEOUT)
    assert resp1.status_code == 200
    json_resp1 = resp1.json()
    assert json_resp1.get("inserted") is True
    entry = json_resp1.get("entry")
    assert isinstance(entry, dict)
    assert entry.get("run_id") == run_id
    assert abs(entry.get("quoted_credits") - payload["quote_credits"]) < 0.0001
    assert abs(entry.get("actual_credits") - payload["actual_credits"]) < 0.0001

    # Second POST with same run_id should return inserted false and entry null
    resp2 = requests.post(run_record_url, json=payload, headers=headers, timeout=TIMEOUT)
    assert resp2.status_code == 200
    json_resp2 = resp2.json()
    assert json_resp2.get("inserted") is False
    assert json_resp2.get("entry") is None


test_post_run_record_is_idempotent_on_duplicate_run_id()