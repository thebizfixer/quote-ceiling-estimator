import requests

BASE_URL = "http://localhost:8000"
TIMEOUT = 30

def test_post_estimate_rejects_invalid_or_missing_fields():
    # Reset cache/state before test as per instructions
    reset_resp = requests.post(f"{BASE_URL}/reset", timeout=TIMEOUT)
    assert reset_resp.status_code == 200

    # Attempt POST /estimate with missing target_population_size (empty body)
    resp_empty = requests.post(f"{BASE_URL}/estimate", json={}, timeout=TIMEOUT)
    assert resp_empty.status_code == 422
    assert "detail" in resp_empty.json()

    # Attempt POST /estimate with target_population_size as None (invalid type)
    payload_null_population = {
        "target_population_size": None,
        "channels": [],
        "tier_name": "Curious"
    }
    resp_null = requests.post(f"{BASE_URL}/estimate", json=payload_null_population, timeout=TIMEOUT)
    assert resp_null.status_code == 422
    assert "detail" in resp_null.json()

    # Attempt POST /estimate with extra unknown field (should produce 422 due to extra=forbid)
    payload_extra_field = {
        "target_population_size": 10,
        "channels": [],
        "tier_name": "Curious",
        "unexpected_field": "value"
    }
    resp_extra = requests.post(f"{BASE_URL}/estimate", json=payload_extra_field, timeout=TIMEOUT)
    assert resp_extra.status_code == 422
    assert "detail" in resp_extra.json()

test_post_estimate_rejects_invalid_or_missing_fields()