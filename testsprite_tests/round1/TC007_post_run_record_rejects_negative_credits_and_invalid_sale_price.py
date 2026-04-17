import requests

BASE_URL = "http://localhost:8000"
TIMEOUT = 30
HEADERS = {"Content-Type": "application/json"}


def test_post_run_record_rejects_negative_credits_and_invalid_sale_price():
    reset_url = f"{BASE_URL}/reset"
    record_url = f"{BASE_URL}/run/record"

    # Reset before test run_id insertions (idempotency set clearing)
    try:
        resp_reset = requests.post(reset_url, timeout=TIMEOUT)
        resp_reset.raise_for_status()
    except Exception as e:
        raise AssertionError(f"POST /reset failed: {e}")

    test_cases = [
        # Negative quote_credits
        {
            "payload": {
                "run_id": "neg-quote-credits",
                "quote_credits": -1.0,
                "actual_credits": 5.0,
                "sale_usd_per_credit": 0.01,
            },
            "expected_status": 422,
        },
        # Negative actual_credits
        {
            "payload": {
                "run_id": "neg-actual-credits",
                "quote_credits": 5.0,
                "actual_credits": -1.0,
                "sale_usd_per_credit": 0.01,
            },
            "expected_status": 422,
        },
        # sale_usd_per_credit < 0
        {
            "payload": {
                "run_id": "neg-sale-price",
                "quote_credits": 5.0,
                "actual_credits": 5.0,
                "sale_usd_per_credit": -0.01,
            },
            "expected_status": 422,
        },
        # sale_usd_per_credit > 10
        {
            "payload": {
                "run_id": "too-high-sale-price",
                "quote_credits": 5.0,
                "actual_credits": 5.0,
                "sale_usd_per_credit": 10.01,
            },
            "expected_status": 422,
        },
    ]

    for case in test_cases:
        try:
            resp = requests.post(
                record_url, json=case["payload"], headers=HEADERS, timeout=TIMEOUT
            )
        except Exception as e:
            raise AssertionError(f"POST /run/record failed: {e}")

        assert resp.status_code == case["expected_status"], (
            f"Expected HTTP {case['expected_status']} but got {resp.status_code} for payload {case['payload']}"
        )

        json_resp = {}
        try:
            json_resp = resp.json()
        except Exception:
            pass  # Response might not be JSON, but it should be

        # Validate presence of Pydantic validation error detail in response for 422
        if case["expected_status"] == 422:
            detail = json_resp.get("detail")
            assert detail, f"Missing 'detail' in 422 response for payload {case['payload']}"
            # Pydantic validation errors usually return a list or dict with errors inside 'detail'
            assert (
                isinstance(detail, (list, dict))
                or "validation" in str(detail).lower()
            ), f"Unexpected 'detail' format in 422 response: {detail}"


test_post_run_record_rejects_negative_credits_and_invalid_sale_price()