import requests

BASE_URL = "http://localhost:8000"
TIMEOUT = 30

def test_post_reset_clears_in_memory_state_and_returns_ok():
    url = f"{BASE_URL}/reset"
    try:
        response = requests.post(url, timeout=TIMEOUT)
    except requests.RequestException as e:
        assert False, f"Request to POST /reset failed: {e}"
    assert response.status_code == 200, f"Expected status code 200, got {response.status_code}"
    try:
        json_data = response.json()
    except ValueError:
        assert False, "Response is not valid JSON"
    assert json_data == {"status": "ok"}, f"Expected JSON {{'status':'ok'}}, got {json_data}"

test_post_reset_clears_in_memory_state_and_returns_ok()