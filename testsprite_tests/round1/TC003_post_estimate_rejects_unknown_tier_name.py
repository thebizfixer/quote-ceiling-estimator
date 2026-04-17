import requests

BASE_URL = "http://localhost:8000"
TIMEOUT = 30


def test_post_estimate_rejects_unknown_tier_name():
    # Reset to wipe _SEEN and _QUOTE_CACHE before the test
    reset_response = requests.post(f"{BASE_URL}/reset", timeout=TIMEOUT)
    assert reset_response.status_code == 200

    payload = {
        "target_population_size": 25,
        "channels": [],
        "custom_url_count": 0,
        "tier_name": "UnknownTier"
    }
    headers = {"Content-Type": "application/json"}

    response = requests.post(f"{BASE_URL}/estimate", json=payload, headers=headers, timeout=TIMEOUT)
    assert response.status_code == 400
    json_response = response.json()
    assert "detail" in json_response
    assert json_response["detail"] == "Unknown tier_name"


test_post_estimate_rejects_unknown_tier_name()