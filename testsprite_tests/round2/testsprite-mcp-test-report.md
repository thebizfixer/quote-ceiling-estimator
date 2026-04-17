# TestSprite AI Testing Report (MCP) — Round 2

---

## 1️⃣ Document Metadata

- **Project Name:** quote-ceiling-estimator
- **Round:** 2 of 2
- **Date:** 2026-04-17
- **Prepared by:** TestSprite AI Team (raw) + engineering classification (this file)
- **Scope:** `POST /estimate`, `POST /run/record`, `GET /health`, `POST /reset`
- **Delta from Round 1:** 3 → 10 tests passing. Previously ambiguous or under-specified contract surfaces (unknown-tier detail, entry schema, zero-quote semantics, `/reset` visibility) are now green and locked down.

---

## 2️⃣ Requirement Validation Summary

### Requirement R1 — Health probe exposes service status and per-process counters

- **Description:** `GET /health` returns 200 with `status`, `version`, `seen_count`, `cached_quotes`.

| Test | Status | Analysis |
|------|--------|----------|
| [TC001](./TC001_get_health_returns_service_status_and_counters.py) | ✅ Passed | Verifies 200 status, all four fields, and correct types. Unchanged from Round 1. |

### Requirement R2 — Snapshot estimator returns a deterministic quote contract

- **Description:** `POST /estimate` returns a `SnapshotEstimate` (pydantic v2) with `credits`, `cost_usd`, `pipeline_seconds`, `per_agent[]` (with `target_size`, `p50_seconds`, `credits`), `tier_at_quote`, `computed_at`.

| Test | Status | Analysis |
|------|--------|----------|
| [TC002](./TC002_post_estimate_returns_snapshotestimate_for_valid_tier.py) | ✅ Passed | Now asserts only real contract fields — no spurious `target_samples`. Round 2 generator correctly descended into `per_agent[].target_size` after the code-summary correction. |
| [TC004](./TC004_post_estimate_rejects_extra_or_invalid_fields_with_422.py) | ✅ Passed | Missing fields, null fields, and extra fields (`extra=forbid`) all return 422 with a pydantic `detail`. |

### Requirement R3 — Unknown tier is rejected with a stable error contract

- **Description:** `POST /estimate` with an unknown `tier_name` returns 400 with stable `detail == "Unknown tier_name"` and an `X-Known-Tiers` response header enumerating tier names.

| Test | Status | Analysis |
|------|--------|----------|
| [TC003](./TC003_post_estimate_rejects_unknown_tier_with_400_and_known_tiers_header.py) | ✅ Passed | The Round-1 fix (moving diagnostic context out of `detail` and into an `X-Known-Tiers` header) produces a stable, machine-consumable contract. Round 2 validates both. |

### Requirement R4 — `POST /run/record` enforces the three invariants

- **Description:** Double-entry (`billed + absorbed == actual`), ceiling (`billed <= quoted`), idempotency on `run_id`. Entry exposes derived USD fields (`sale_basis_usd`, `platform_absorbed_usd`) — not a raw `sale_usd_per_credit` passthrough.

| Test | Status | Analysis |
|------|--------|----------|
| [TC005](./TC005_post_run_record_inserts_and_enforces_quote_ceiling_on_first_submission.py) | ✅ Passed | First POST inserts, `billed <= quoted`, `billed + absorbed == actual`, derived USD fields populated. |
| [TC007](./TC007_post_run_record_is_idempotent_on_duplicate_run_id.py) | ✅ Passed | Second POST with the same `run_id` returns `{inserted: false, entry: null}`. |

### Requirement R5 — Zero-quote is a valid absorption path

- **Description:** `POST /run/record` with `quote_credits == 0` and `actual_credits > 0` is **not** a domain violation — it represents a legitimate zero ceiling. Result: `billed = 0`, `absorbed = actual`, `enforced = true`, status 200.

| Test | Status | Analysis |
|------|--------|----------|
| [TC006](./TC006_post_run_record_allows_zero_quote_and_absorbs_actual_credits.py) | ✅ Passed | The contract clarification in the Round-2 code summary let the generator correctly express the absorption semantics; Round 1's TC008 mis-assumption (400) does not reappear. |

### Requirement R6 — Pydantic input validation on `/run/record`

- **Description:** Negative `quote_credits`, negative `actual_credits`, and `sale_usd_per_credit` outside `[0, 10]` return 422.

| Test | Status | Analysis |
|------|--------|----------|
| [TC008](./TC008_post_run_record_rejects_negative_credits_and_invalid_sale_usd_per_credit_with_422.py) | ✅ Passed | All four boundary payloads rejected with pydantic `detail`. |

### Requirement R7 — Test-only state reset

- **Description:** `POST /reset` clears `_SEEN` and `_QUOTE_CACHE`. The endpoint is hidden from OpenAPI but returns 200; `GET /reset` must return 405.

| Test | Status | Analysis |
|------|--------|----------|
| [TC009](./TC009_post_reset_clears_in_memory_state_and_returns_ok.py) | ✅ Passed | `POST /reset` returns `{"status":"ok"}` and drops counters to 0 on subsequent `/health`. |
| [TC010](./TC010_get_reset_method_not_allowed.py) | ✅ Passed | `GET /reset` returns 405 (FastAPI's default method-router response). |

---

## 3️⃣ Coverage & Matching Metrics

| Requirement | Total Tests | ✅ Passed | ❌ Failed |
|-------------|-------------|-----------|-----------|
| R1 Health probe | 1 | 1 | 0 |
| R2 Estimator contract | 2 | 2 | 0 |
| R3 Unknown-tier error | 1 | 1 | 0 |
| R4 Three-invariant enforcement | 2 | 2 | 0 |
| R5 Zero-quote absorption | 1 | 1 | 0 |
| R6 Pydantic input validation | 1 | 1 | 0 |
| R7 Test-only state reset | 2 | 2 | 0 |
| **Total** | **10** | **10** | **0** |

**Pass rate:** 100% (10/10)

**Round-1 → Round-2 delta:** 37.5% → 100% (+62.5 pts). Two new test cases (TC009, TC010) added against `/reset`; no regressions.

---

## 4️⃣ Key Gaps / Risks

### Closed in Round 2

- ✅ **Contract under-specification** in `code_summary.yaml` (Round 1 root cause). Fixed by enumerating response fields accurately and documenting the zero-quote semantics explicitly.
- ✅ **Unknown-tier error string stability.** Fixed by extracting the diagnostic list into the `X-Known-Tiers` header and pinning `detail == "Unknown tier_name"`.
- ✅ **`/reset` visibility.** Documented in the code summary, now exercised by TC009/TC010.

### Not exercised by TestSprite (owned by pytest suite)

These gaps are intentionally kept inside the project's local pytest coverage (`tests/test_round1_gaps.py`) rather than escalated to TestSprite, because they require deterministic clock control, in-process threading, or precise float boundaries that are awkward to express over HTTP alone:

- **Concurrent idempotency under lock contention** — 8 threads racing on the same `run_id`, verifying `inserted == True` fires exactly once. *Covered by `TestConcurrentIdempotency`.*
- **Sub-unit float drift on double-entry invariant** — `actual = quote + 1e-7` and `actual == quote` to pin the 1e-6 rounding tolerance. *Covered by `TestFloatPrecisionBoundary`.*
- **`target_population_size == 100_000` (max boundary) and `== 100_001` (overflow)** — confirms the estimator handles the largest legal input inside the 30 s TestSprite timeout. *Covered by `TestLargeTargetBoundary`.*
- **Non-JSON / wrong Content-Type / truncated body** on both endpoints. *Covered by `TestMalformedRequests`.*
- **`run_id` length boundaries (empty, 201 chars) and `sale_usd_per_credit == 10.0001`.** *Covered by `TestMalformedRequests`.*

**Total coverage:** 10 TestSprite cases + 16 pytest edge cases = **26 distinct contract assertions**, plus 33 unit tests over the pure `apply_quote_ceiling`/`estimator`/`sale_usd`/`runtime_stats` core — **59 tests, all green.**

### Out of scope (by design)

- Persistence of the quote / seen-set. Demo harness only.
- Mixing two callers' `run_id` namespaces. Idempotency set is per-process.
- Currency / locale on `cost_usd`. Always sales-price USD per the product-terminology rule; other display currencies would wrap this library, not replace its contract.
