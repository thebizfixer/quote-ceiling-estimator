import requests

BASE_URL = "http://localhost:8000"
TIMEOUT = 30

def test_get_health_returns_service_status_and_counters():
    reset_resp = requests.post(f"{BASE_URL}/reset", timeout=TIMEOUT)
    assert reset_resp.status_code == 200
    assert reset_resp.headers.get("Content-Type", "").startswith("application/json")
    json_reset = reset_resp.json()
    assert json_reset.get("status") == "ok"

    resp = requests.get(f"{BASE_URL}/health", timeout=TIMEOUT)
    assert resp.status_code == 200
    assert resp.headers.get("Content-Type", "").startswith("application/json")
    json_data = resp.json()

    assert isinstance(json_data, dict)
    assert "status" in json_data and isinstance(json_data["status"], str)
    assert "version" in json_data and isinstance(json_data["version"], str)
    assert "seen_count" in json_data and isinstance(json_data["seen_count"], int)
    assert "cached_quotes" in json_data and isinstance(json_data["cached_quotes"], int)

    # Additional sanity checks for values
    assert json_data["status"].lower() in {"ok", "healthy", "running", "up", "available", "active"} or len(json_data["status"]) > 0
    assert len(json_data["version"]) > 0
    assert json_data["seen_count"] >= 0
    assert json_data["cached_quotes"] >= 0

test_get_health_returns_service_status_and_counters()