import requests

BASE_URL = "http://localhost:8000"
TIMEOUT = 30

def test_post_estimate_rejects_unknown_tier_with_400_and_known_tiers_header():
    # Reset state before test
    reset_resp = requests.post(f"{BASE_URL}/reset", timeout=TIMEOUT)
    assert reset_resp.status_code == 200
    assert reset_resp.json() == {"status": "ok"}

    # Prepare payload with unknown tier_name
    payload = {
        "target_population_size": 10,
        "tier_name": "UnknownTier"
    }

    headers = {"Content-Type": "application/json"}

    resp = requests.post(f"{BASE_URL}/estimate", json=payload, headers=headers, timeout=TIMEOUT)

    # Validate status code and response
    assert resp.status_code == 400

    # Validate response body exactly
    body = resp.json()
    assert body == {"detail": "Unknown tier_name"}

    # Validate X-Known-Tiers header presence and correctness (comma-separated, sorted)
    assert "X-Known-Tiers" in resp.headers
    known_tiers = resp.headers["X-Known-Tiers"]
    expected_tiers = "Curious,Institutional,Investigator,Researcher"
    # The ordering required is comma-separated sorted list, 
    # which is alphabetical order
    assert known_tiers == expected_tiers

test_post_estimate_rejects_unknown_tier_with_400_and_known_tiers_header()
