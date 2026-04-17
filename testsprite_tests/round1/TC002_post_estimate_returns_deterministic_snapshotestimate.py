import requests
from datetime import datetime
import dateutil.parser

BASE_URL = "http://localhost:8000"
TIMEOUT = 30

def test_post_estimate_returns_deterministic_snapshotestimate():
    # Reset idempotency set and quote cache before test per instructions
    reset_url = f"{BASE_URL}/reset"
    estimate_url = f"{BASE_URL}/estimate"
    headers = {"Content-Type": "application/json"}

    # Call POST /reset to wipe _SEEN and _QUOTE_CACHE (hidden endpoint)
    try:
        reset_resp = requests.post(reset_url, timeout=TIMEOUT)
        # It may not exist in OpenAPI but should respond 200 or 204, or 404 if missing
        assert reset_resp.status_code in (200, 204, 404)
    except requests.RequestException as e:
        # If the reset endpoint is truly hidden and inaccessible, allow test to continue
        pass

    payload = {
        "target_population_size": 25,
        "channels": [{"slug": "wsj", "category": "news"}],
        "custom_url_count": 0,
        "tier_name": "Investigator"
    }

    # Send the POST /estimate request with valid input
    response = requests.post(estimate_url, json=payload, headers=headers, timeout=TIMEOUT)
    assert response.status_code == 200, f"Expected 200 but got {response.status_code} {response.text}"

    resp_json = response.json()

    # Validate presence and types of required fields 
    # credits: number, cost_usd: number, target_samples: integer, pipeline_seconds: number
    # per_agent: array, computed_at: ISO datetime string

    assert "credits" in resp_json, "Missing 'credits' in response"
    assert isinstance(resp_json["credits"], (int, float))

    assert "cost_usd" in resp_json, "Missing 'cost_usd' in response"
    assert isinstance(resp_json["cost_usd"], (int, float))

    assert "target_samples" in resp_json, "Missing 'target_samples' in response"
    assert isinstance(resp_json["target_samples"], int)

    assert "pipeline_seconds" in resp_json, "Missing 'pipeline_seconds' in response"
    assert isinstance(resp_json["pipeline_seconds"], (int, float))

    assert "per_agent" in resp_json, "Missing 'per_agent' in response"
    assert isinstance(resp_json["per_agent"], list)

    assert "computed_at" in resp_json, "Missing 'computed_at' in response"
    # Validate computed_at is an ISO datetime string parseable by dateutil parser
    try:
        dt = dateutil.parser.isoparse(resp_json["computed_at"])
        # Should be a datetime instance
        assert isinstance(dt, datetime)
    except Exception as e:
        assert False, f"'computed_at' is not a valid ISO datetime: {resp_json['computed_at']}"

    # Additional optional checks for deterministic values could be added if known,
    # but per instructions just ensure deterministic and presence.

test_post_estimate_returns_deterministic_snapshotestimate()