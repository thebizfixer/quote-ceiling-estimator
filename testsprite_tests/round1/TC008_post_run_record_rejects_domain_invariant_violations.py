import requests

BASE_URL = "http://localhost:8000"
TIMEOUT = 30
HEADERS = {"Content-Type": "application/json"}


def test_post_run_record_rejects_domain_invariant_violations():
    # Reset idempotency set and quote cache before test
    reset_url = f"{BASE_URL}/reset"
    post_reset = requests.post(reset_url, timeout=TIMEOUT)
    assert post_reset.status_code == 200, f"Reset failed with status code {post_reset.status_code}"

    run_record_url = f"{BASE_URL}/run/record"
    payload = {
        "run_id": "domain-invariant-test-1",
        "quote_credits": 0.0,
        "actual_credits": 1.0,
        "sale_usd_per_credit": 0.01
    }

    response = requests.post(run_record_url, json=payload, headers=HEADERS, timeout=TIMEOUT)

    assert response.status_code == 400, f"Expected status 400 but got {response.status_code}"
    body = response.json()
    assert "detail" in body, "Response JSON missing 'detail' field"
    assert body["detail"] == "Invariant violation", f"Expected detail 'Invariant violation' but got {body['detail']}"


test_post_run_record_rejects_domain_invariant_violations()