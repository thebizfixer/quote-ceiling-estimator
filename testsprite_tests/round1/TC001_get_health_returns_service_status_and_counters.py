import requests

BASE_URL = "http://localhost:8000"
TIMEOUT = 30

def test_get_health_returns_service_status_and_counters():
    url = f"{BASE_URL}/health"
    try:
        response = requests.get(url, timeout=TIMEOUT)
    except requests.RequestException as e:
        assert False, f"Request to /health failed: {e}"
    assert response.status_code == 200, f"Expected status code 200, got {response.status_code}"
    try:
        data = response.json()
    except ValueError:
        assert False, "Response is not valid JSON"
    # Validate expected keys and types
    expected_keys = {
        "status": str,
        "version": str,
        "seen_count": int,
        "cached_quotes": int
    }
    for key, val_type in expected_keys.items():
        assert key in data, f"Response JSON missing key: {key}"
        assert isinstance(data[key], val_type), f"Key '{key}' expected type {val_type.__name__}, got {type(data[key]).__name__}"

test_get_health_returns_service_status_and_counters()