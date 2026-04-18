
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
- **Test Visualization and Result:** https://www.testsprite.com/dashboard/mcp/tests/279be2a0-1644-456d-b470-6b87751036ee/9f01b2ba-3377-4b11-8f68-447fc07b5e2d
- **Status:** ✅ Passed
- **Analysis / Findings:** See test status, error trace, and TestSprite visualization link above.
---

#### Test TC002 post_estimate_returns_snapshotestimate_for_valid_tier
- **Test Code:** [TC002_post_estimate_returns_snapshotestimate_for_valid_tier.py](./TC002_post_estimate_returns_snapshotestimate_for_valid_tier.py)
- **Test Visualization and Result:** https://www.testsprite.com/dashboard/mcp/tests/279be2a0-1644-456d-b470-6b87751036ee/47ade832-bd26-46e3-8bcd-312d6bc84d05
- **Status:** ✅ Passed
- **Analysis / Findings:** See test status, error trace, and TestSprite visualization link above.
---

#### Test TC003 post_estimate_rejects_unknown_tier_with_400_and_known_tiers_header
- **Test Code:** [TC003_post_estimate_rejects_unknown_tier_with_400_and_known_tiers_header.py](./TC003_post_estimate_rejects_unknown_tier_with_400_and_known_tiers_header.py)
- **Test Visualization and Result:** https://www.testsprite.com/dashboard/mcp/tests/279be2a0-1644-456d-b470-6b87751036ee/a69996d8-8d6c-4bce-aa92-66fdd0e884ef
- **Status:** ✅ Passed
- **Analysis / Findings:** See test status, error trace, and TestSprite visualization link above.
---

#### Test TC004 post_estimate_rejects_extra_or_invalid_fields_with_422
- **Test Code:** [TC004_post_estimate_rejects_extra_or_invalid_fields_with_422.py](./TC004_post_estimate_rejects_extra_or_invalid_fields_with_422.py)
- **Test Visualization and Result:** https://www.testsprite.com/dashboard/mcp/tests/279be2a0-1644-456d-b470-6b87751036ee/96438e79-c7f7-4c14-bd01-c404e6470c01
- **Status:** ✅ Passed
- **Analysis / Findings:** See test status, error trace, and TestSprite visualization link above.
---

#### Test TC005 post_run_record_inserts_and_enforces_quote_ceiling_on_first_submission
- **Test Code:** [TC005_post_run_record_inserts_and_enforces_quote_ceiling_on_first_submission.py](./TC005_post_run_record_inserts_and_enforces_quote_ceiling_on_first_submission.py)
- **Test Visualization and Result:** https://www.testsprite.com/dashboard/mcp/tests/279be2a0-1644-456d-b470-6b87751036ee/d4d18978-dc4f-4567-b936-6047d44b9958
- **Status:** ✅ Passed
- **Analysis / Findings:** See test status, error trace, and TestSprite visualization link above.
---

#### Test TC006 post_run_record_allows_zero_quote_and_absorbs_actual_credits
- **Test Code:** [TC006_post_run_record_allows_zero_quote_and_absorbs_actual_credits.py](./TC006_post_run_record_allows_zero_quote_and_absorbs_actual_credits.py)
- **Test Visualization and Result:** https://www.testsprite.com/dashboard/mcp/tests/279be2a0-1644-456d-b470-6b87751036ee/bf21f6ec-f191-4792-9288-e699a47fd10d
- **Status:** ✅ Passed
- **Analysis / Findings:** See test status, error trace, and TestSprite visualization link above.
---

#### Test TC007 post_run_record_is_idempotent_on_duplicate_run_id
- **Test Code:** [TC007_post_run_record_is_idempotent_on_duplicate_run_id.py](./TC007_post_run_record_is_idempotent_on_duplicate_run_id.py)
- **Test Visualization and Result:** https://www.testsprite.com/dashboard/mcp/tests/279be2a0-1644-456d-b470-6b87751036ee/d0e4f729-e356-4ba1-9245-1ad3da7f8106
- **Status:** ✅ Passed
- **Analysis / Findings:** See test status, error trace, and TestSprite visualization link above.
---

#### Test TC008 post_run_record_rejects_negative_credits_and_invalid_sale_usd_per_credit_with_422
- **Test Code:** [TC008_post_run_record_rejects_negative_credits_and_invalid_sale_usd_per_credit_with_422.py](./TC008_post_run_record_rejects_negative_credits_and_invalid_sale_usd_per_credit_with_422.py)
- **Test Visualization and Result:** https://www.testsprite.com/dashboard/mcp/tests/279be2a0-1644-456d-b470-6b87751036ee/d4b15887-dfc6-4f61-9ee9-ea42bc3f65f8
- **Status:** ✅ Passed
- **Analysis / Findings:** See test status, error trace, and TestSprite visualization link above.
---

#### Test TC009 post_reset_clears_in_memory_state_and_returns_ok
- **Test Code:** [TC009_post_reset_clears_in_memory_state_and_returns_ok.py](./TC009_post_reset_clears_in_memory_state_and_returns_ok.py)
- **Test Visualization and Result:** https://www.testsprite.com/dashboard/mcp/tests/279be2a0-1644-456d-b470-6b87751036ee/025710b6-f6c0-49ee-bd62-fc183b65aab7
- **Status:** ✅ Passed
- **Analysis / Findings:** See test status, error trace, and TestSprite visualization link above.
---

#### Test TC010 get_reset_method_not_allowed
- **Test Code:** [TC010_get_reset_method_not_allowed.py](./TC010_get_reset_method_not_allowed.py)
- **Test Visualization and Result:** https://www.testsprite.com/dashboard/mcp/tests/279be2a0-1644-456d-b470-6b87751036ee/9fa6c442-4e6e-432e-989a-154d177f1aac
- **Status:** ✅ Passed
- **Analysis / Findings:** See test status, error trace, and TestSprite visualization link above.
---


## 3️⃣ Coverage & Matching Metrics

- **100.00** of tests passed

| Requirement        | Total Tests | ✅ Passed | ❌ Failed  |
|--------------------|-------------|-----------|------------|
| ...                | ...         | ...       | ...        |
---


## 4️⃣ Key Gaps / Risks
{AI_GNERATED_KET_GAPS_AND_RISKS}
---