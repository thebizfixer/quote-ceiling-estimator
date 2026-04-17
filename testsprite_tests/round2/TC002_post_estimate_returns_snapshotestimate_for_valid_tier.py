import requests
from datetime import datetime

BASE_URL = "http://localhost:8000"
TIMEOUT = 30

def test_post_estimate_returns_snapshotestimate_for_valid_tier():
    # Reset state before test
    reset_response = requests.post(f"{BASE_URL}/reset", timeout=TIMEOUT)
    assert reset_response.status_code == 200
    assert reset_response.json() == {"status": "ok"}

    payload = {
        "target_population_size": 25,
        "channels": [{"slug": "wsj", "category": "news"}],
        "custom_url_count": 0,
        "tier_name": "Investigator"
    }

    response = requests.post(f"{BASE_URL}/estimate", json=payload, timeout=TIMEOUT)
    assert response.status_code == 200

    json_data = response.json()
    # Validate top-level keys and types
    assert json_data.get("version") == "v1"
    assert isinstance(json_data.get("credits"), (int, float)) and json_data["credits"] >= 0
    assert isinstance(json_data.get("cost_usd"), (int, float)) and json_data["cost_usd"] >= 0
    assert isinstance(json_data.get("pipeline_seconds"), (int, float)) and json_data["pipeline_seconds"] >= 0
    assert isinstance(json_data.get("per_agent"), list) and len(json_data["per_agent"]) > 0
    assert json_data.get("tier_at_quote") == "Investigator"
    assert isinstance(json_data.get("computed_at"), str)
    # Validate that computed_at is a valid ISO-8601 datetime string in UTC
    try:
        dt = datetime.fromisoformat(json_data["computed_at"].replace("Z", "+00:00"))
    except Exception:
        assert False, "computed_at is not a valid ISO-8601 datetime string"

    # Validate per_agent array elements
    for agent in json_data["per_agent"]:
        assert isinstance(agent.get("agent_id"), int)
        assert isinstance(agent.get("channel"), str)
        assert agent.get("pipeline") in ("agent", "search_fetch", "curious_agent_fetch")
        assert isinstance(agent.get("target_size"), int)
        assert agent.get("target_size") >= 0
        assert isinstance(agent.get("p50_seconds"), (int, float)) and agent["p50_seconds"] >= 0
        assert isinstance(agent.get("credits"), (int, float)) and agent["credits"] >= 0

    assert isinstance(json_data.get("parallel_gather_priced_in"), bool)
    # stats_version can be string or null (None in Python)
    stats_version = json_data.get("stats_version")
    assert (isinstance(stats_version, str) or stats_version is None)

test_post_estimate_returns_snapshotestimate_for_valid_tier()