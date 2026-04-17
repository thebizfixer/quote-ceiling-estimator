import requests

BASE_URL = "http://localhost:8000"
TIMEOUT = 30

def test_post_estimate_rejects_extra_or_invalid_fields_with_422():
    reset_url = f"{BASE_URL}/reset"
    estimate_url = f"{BASE_URL}/estimate"

    # Reset server state before test
    reset_resp = requests.post(reset_url, timeout=TIMEOUT)
    assert reset_resp.status_code == 200
    assert reset_resp.json() == {"status": "ok"}

    # Prepare payload with extra and invalid fields
    payload = {
        "target_population_size": 25,
        "channels": [{"slug": "wsj", "category": "news"}],
        "custom_url_count": 0,
        "tier_name": "Investigator",
        "extra_field": "invalid",
        "channels": [{"slug": "wsj", "category": "news"}],
        "invalid_field": 123
    }

    headers = {"Content-Type": "application/json"}
    resp = requests.post(estimate_url, json=payload, headers=headers, timeout=TIMEOUT)
    assert resp.status_code == 422

    # Expect the response body to be a pydantic validation error list (array or dict with 'detail')
    json_resp = resp.json()
    assert isinstance(json_resp, dict)
    # Pydantic validation errors are usually under a 'detail' key containing a list of errors
    assert "detail" in json_resp
    # detail should be a list of validation errors
    assert isinstance(json_resp["detail"], list)
    assert len(json_resp["detail"]) >= 1

test_post_estimate_rejects_extra_or_invalid_fields_with_422()