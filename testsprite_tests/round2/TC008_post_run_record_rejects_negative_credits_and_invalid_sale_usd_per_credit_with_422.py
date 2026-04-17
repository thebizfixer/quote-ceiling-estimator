import requests

BASE_URL = "http://localhost:8000"
RESET_URL = f"{BASE_URL}/reset"
RUN_RECORD_URL = f"{BASE_URL}/run/record"

def test_post_run_record_rejects_negative_credits_and_invalid_sale_usd_per_credit_with_422():
    # Reset state before test
    resp = requests.post(RESET_URL, timeout=30)
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}

    error_cases = [
        # Negative quote_credits
        {
            "run_id": "test-neg-quote",
            "quote_credits": -1.0,
            "actual_credits": 1.0,
            "sale_usd_per_credit": 1.0,
        },
        # Negative actual_credits
        {
            "run_id": "test-neg-actual",
            "quote_credits": 1.0,
            "actual_credits": -1.0,
            "sale_usd_per_credit": 1.0,
        },
        # sale_usd_per_credit < 0
        {
            "run_id": "test-neg-sale",
            "quote_credits": 1.0,
            "actual_credits": 1.0,
            "sale_usd_per_credit": -0.01,
        },
        # sale_usd_per_credit > 10
        {
            "run_id": "test-sale-over",
            "quote_credits": 1.0,
            "actual_credits": 1.0,
            "sale_usd_per_credit": 10.01,
        },
    ]

    headers = {"Content-Type": "application/json"}

    for case in error_cases:
        response = requests.post(RUN_RECORD_URL, json=case, headers=headers, timeout=30)
        assert response.status_code == 422, f"Expected 422 for case: {case}"
        json_resp = response.json()
        # Validate that response is a pydantic validation error list (a list of dicts with validation details)
        assert isinstance(json_resp.get("detail"), list), f"detail is not a list in response: {json_resp}"
        assert len(json_resp["detail"]) > 0, f"Validation error list empty in response: {json_resp}"
        # Each error should contain loc, msg, type keys typical of pydantic validation error
        for error in json_resp["detail"]:
            assert "loc" in error and "msg" in error and "type" in error, f"Missing keys in error detail: {error}"

test_post_run_record_rejects_negative_credits_and_invalid_sale_usd_per_credit_with_422()