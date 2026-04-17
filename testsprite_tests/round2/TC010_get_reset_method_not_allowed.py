import requests

BASE_URL = "http://localhost:8000"
TIMEOUT = 30

def test_get_reset_method_not_allowed():
    url = f"{BASE_URL}/reset"
    try:
        response = requests.get(url, timeout=TIMEOUT)
        assert response.status_code == 405, f"Expected status code 405 but got {response.status_code}"
        allow_header = response.headers.get("Allow", "")
        # The Allow header should indicate that POST is allowed, GET is not
        assert "POST" in allow_header, f"'Allow' header does not include POST: {allow_header}"
        assert "GET" not in allow_header or allow_header == "POST", f"'Allow' header incorrectly includes GET: {allow_header}"
    except requests.RequestException as e:
        assert False, f"Request failed: {e}"

test_get_reset_method_not_allowed()