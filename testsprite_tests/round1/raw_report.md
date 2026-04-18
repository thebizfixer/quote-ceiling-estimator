
# TestSprite AI Testing Report(MCP)

---

## 1️⃣ Document Metadata
- **Project Name:** quote-ceiling-estimator
- **Date:** 2026-04-17
- **Prepared by:** TestSprite AI Team

---

## 2️⃣ Requirement Validation Summary

#### Test TC001 get_health_returns_service_status_and_counters
- **Test Code:** [TC001_get_health_returns_service_status_and_counters.py](./TC001_get_health_returns_service_status_and_counters.py)
- **Test Visualization and Result:** https://www.testsprite.com/dashboard/mcp/tests/4aed06a2-c1ec-48e4-bc87-a09dcbb97dce/d1d71983-e2f6-407f-b666-b21ddf5a0689
- **Status:** ✅ Passed
- **Analysis / Findings:** See test status, error trace, and TestSprite visualization link above.
---

#### Test TC002 post_estimate_returns_deterministic_snapshotestimate
- **Test Code:** [TC002_post_estimate_returns_deterministic_snapshotestimate.py](./TC002_post_estimate_returns_deterministic_snapshotestimate.py)
- **Test Error:** Traceback (most recent call last):
  File "/var/task/handler.py", line 258, in run_with_retry
    exec(code, exec_env)
  File "<string>", line 67, in <module>
  File "<string>", line 46, in test_post_estimate_returns_deterministic_snapshotestimate
AssertionError: Missing 'target_samples' in response

- **Test Visualization and Result:** https://www.testsprite.com/dashboard/mcp/tests/4aed06a2-c1ec-48e4-bc87-a09dcbb97dce/1032ed87-79c0-477d-ad10-d36c298c0138
- **Status:** ❌ Failed
- **Analysis / Findings:** See test status, error trace, and TestSprite visualization link above.
---

#### Test TC003 post_estimate_rejects_unknown_tier_name
- **Test Code:** [TC003_post_estimate_rejects_unknown_tier_name.py](./TC003_post_estimate_rejects_unknown_tier_name.py)
- **Test Error:** Traceback (most recent call last):
  File "/var/task/handler.py", line 258, in run_with_retry
    exec(code, exec_env)
  File "<string>", line 27, in <module>
  File "<string>", line 24, in test_post_estimate_rejects_unknown_tier_name
AssertionError

- **Test Visualization and Result:** https://www.testsprite.com/dashboard/mcp/tests/4aed06a2-c1ec-48e4-bc87-a09dcbb97dce/9c183699-a912-4b77-ba23-1514bbd44980
- **Status:** ❌ Failed
- **Analysis / Findings:** See test status, error trace, and TestSprite visualization link above.
---

#### Test TC004 post_estimate_rejects_invalid_or_missing_fields
- **Test Code:** [TC004_post_estimate_rejects_invalid_or_missing_fields.py](./TC004_post_estimate_rejects_invalid_or_missing_fields.py)
- **Test Visualization and Result:** https://www.testsprite.com/dashboard/mcp/tests/4aed06a2-c1ec-48e4-bc87-a09dcbb97dce/8959508d-0504-412e-9658-8520a8bbcc14
- **Status:** ✅ Passed
- **Analysis / Findings:** See test status, error trace, and TestSprite visualization link above.
---

#### Test TC005 post_run_record_inserts_new_run_and_enforces_invariants
- **Test Code:** [TC005_post_run_record_inserts_new_run_and_enforces_invariants.py](./TC005_post_run_record_inserts_new_run_and_enforces_invariants.py)
- **Test Error:** Traceback (most recent call last):
  File "/var/task/handler.py", line 258, in run_with_retry
    exec(code, exec_env)
  File "<string>", line 65, in <module>
  File "<string>", line 35, in test_post_run_record_inserts_new_run_and_enforces_invariants
AssertionError: sale_usd_per_credit must be present and not None

- **Test Visualization and Result:** https://www.testsprite.com/dashboard/mcp/tests/4aed06a2-c1ec-48e4-bc87-a09dcbb97dce/c7dc9919-f7a3-4259-82d1-04abfc8c2fa9
- **Status:** ❌ Failed
- **Analysis / Findings:** See test status, error trace, and TestSprite visualization link above.
---

#### Test TC006 post_run_record_idempotent_on_duplicate_run_id
- **Test Code:** [TC006_post_run_record_idempotent_on_duplicate_run_id.py](./TC006_post_run_record_idempotent_on_duplicate_run_id.py)
- **Test Error:** Traceback (most recent call last):
  File "/var/task/handler.py", line 258, in run_with_retry
    exec(code, exec_env)
  File "<string>", line 54, in <module>
  File "<string>", line 29, in test_post_run_record_idempotent_on_duplicate_run_id
AssertionError

- **Test Visualization and Result:** https://www.testsprite.com/dashboard/mcp/tests/4aed06a2-c1ec-48e4-bc87-a09dcbb97dce/79b6a348-cd5d-43ef-a2c5-2badfd132f1a
- **Status:** ❌ Failed
- **Analysis / Findings:** See test status, error trace, and TestSprite visualization link above.
---

#### Test TC007 post_run_record_rejects_negative_credits_and_invalid_sale_price
- **Test Code:** [TC007_post_run_record_rejects_negative_credits_and_invalid_sale_price.py](./TC007_post_run_record_rejects_negative_credits_and_invalid_sale_price.py)
- **Test Visualization and Result:** https://www.testsprite.com/dashboard/mcp/tests/4aed06a2-c1ec-48e4-bc87-a09dcbb97dce/f139fc9f-0c8d-4fc0-b4ad-3149ce5452cc
- **Status:** ✅ Passed
- **Analysis / Findings:** See test status, error trace, and TestSprite visualization link above.
---

#### Test TC008 post_run_record_rejects_domain_invariant_violations
- **Test Code:** [TC008_post_run_record_rejects_domain_invariant_violations.py](./TC008_post_run_record_rejects_domain_invariant_violations.py)
- **Test Error:** Traceback (most recent call last):
  File "/var/task/handler.py", line 258, in run_with_retry
    exec(code, exec_env)
  File "<string>", line 30, in <module>
  File "<string>", line 24, in test_post_run_record_rejects_domain_invariant_violations
AssertionError: Expected status 400 but got 200

- **Test Visualization and Result:** https://www.testsprite.com/dashboard/mcp/tests/4aed06a2-c1ec-48e4-bc87-a09dcbb97dce/b9056171-93fe-42d7-9c1e-a4f5723aca51
- **Status:** ❌ Failed
- **Analysis / Findings:** See test status, error trace, and TestSprite visualization link above.
---


## 3️⃣ Coverage & Matching Metrics

- **37.50** of tests passed

| Requirement        | Total Tests | ✅ Passed | ❌ Failed  |
|--------------------|-------------|-----------|------------|
| ...                | ...         | ...       | ...        |
---


## 4️⃣ Key Gaps / Risks
{AI_GNERATED_KET_GAPS_AND_RISKS}
---