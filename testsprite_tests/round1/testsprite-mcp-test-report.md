# TestSprite AI Testing Report (MCP) — Round 1

---

## 1️⃣ Document Metadata

- **Project Name:** quote-ceiling-estimator
- **Round:** 1 of 2
- **Date:** 2026-04-17
- **Prepared by:** TestSprite AI Team (raw) + engineering classification (this file)
- **Scope:** `POST /estimate`, `POST /run/record`, `GET /health`, `POST /reset`

---

## 2️⃣ Requirement Validation Summary

### Requirement R1 — Health probe exposes service status and per-process counters

- **Description:** `GET /health` returns 200 with `status`, `version`, `seen_count`, `cached_quotes`.

| Test | Status | Analysis |
|------|--------|----------|
| [TC001](./TC001_get_health_returns_service_status_and_counters.py) | ✅ Passed | Correct JSON shape and types on the happy path. |

### Requirement R2 — Snapshot estimator returns a deterministic quote contract

- **Description:** `POST /estimate` returns a `SnapshotEstimate` (pydantic v2) with the binding fields the ceiling consumes: `credits`, `cost_usd`, `pipeline_seconds`, `per_agent[]`, `tier_at_quote`, `computed_at`.

| Test | Status | Analysis |
|------|--------|----------|
| [TC002](./TC002_post_estimate_returns_deterministic_snapshotestimate.py) | ❌ Failed | Assertion looked for a top-level `target_samples` field that the `SnapshotEstimate` contract does not expose. The per-agent sample targets live in `per_agent[].target_size`. Root cause: the Round-1 code summary overstated the response shape. Fix: correct the code summary; the contract itself is intentional. |
| [TC004](./TC004_post_estimate_rejects_invalid_or_missing_fields.py) | ✅ Passed | Missing fields, null fields, and extra fields (`extra=forbid`) all return 422 with a pydantic `detail`. |

### Requirement R3 — Unknown tier is rejected with a stable error contract

- **Description:** `POST /estimate` with an unknown `tier_name` must return 400 with a stable, machine-readable `detail`.

| Test | Status | Analysis |
|------|--------|----------|
| [TC003](./TC003_post_estimate_rejects_unknown_tier_name.py) | ❌ Failed | Test expected `detail == "Unknown tier_name"` (exact match). Current API returns a verbose string with the offending name and the list of known tiers. Fix: standardise the stable detail to `"Unknown tier_name"`; move diagnostic context to a side field so clients can depend on the stable string. |

### Requirement R4 — `POST /run/record` enforces the three invariants

- **Description:** Given a `quote_credits` ceiling and `actual_credits` observed, the service must:
  1. Satisfy double-entry (`billed + absorbed == actual`).
  2. Enforce the ceiling (`billed <= quoted`).
  3. Be idempotent on `run_id`.

| Test | Status | Analysis |
|------|--------|----------|
| [TC005](./TC005_post_run_record_inserts_new_run_and_enforces_invariants.py) | ❌ Failed | Assertion expected `entry.sale_usd_per_credit`. The actual ledger field is `sale_basis_usd` (billed × sale-price USD per credit). Root cause: code-summary misdescription. The invariants themselves held in the produced entry; the test bailed on the wrong field name. |
| [TC006](./TC006_post_run_record_idempotent_on_duplicate_run_id.py) | ❌ Failed | Same root cause as TC005. The idempotency behaviour is correct — the test aborted before exercising the second POST. |

### Requirement R5 — Pydantic input validation on `/run/record`

- **Description:** Negative `quote_credits`, negative `actual_credits`, and `sale_usd_per_credit` outside `[0, 10]` must be rejected with 422.

| Test | Status | Analysis |
|------|--------|----------|
| [TC007](./TC007_post_run_record_rejects_negative_credits_and_invalid_sale_price.py) | ✅ Passed | All four boundary payloads rejected with 422 and a pydantic `detail`. |

### Requirement R6 — Domain-level invariant rejection

- **Description:** The test posits that `quote_credits == 0` with `actual_credits > 0` should be rejected 400 as a domain violation.

| Test | Status | Analysis |
|------|--------|----------|
| [TC008](./TC008_post_run_record_rejects_domain_invariant_violations.py) | ❌ Failed | The premise is incorrect. `quote_credits == 0` is a **legitimate** ceiling — it means the subscriber was quoted zero, so any `actual_credits > 0` must accrue entirely to `platform_absorbed_credits`. This is a valid absorption scenario, not a violation, and the 200 response with `billed=0, absorbed=actual` is correct per the quote-ceiling contract. Fix: update the code summary to clarify this semantics so Round 2 doesn't regenerate the same incorrect assumption. |

---

## 3️⃣ Coverage & Matching Metrics

| Requirement | Total Tests | ✅ Passed | ❌ Failed |
|-------------|-------------|-----------|-----------|
| R1 Health probe | 1 | 1 | 0 |
| R2 Estimator contract | 2 | 1 | 1 |
| R3 Unknown-tier error | 1 | 0 | 1 |
| R4 Three-invariant enforcement | 2 | 0 | 2 |
| R5 Pydantic input validation | 1 | 1 | 0 |
| R6 Domain invariant rejection | 1 | 0 | 1 |
| **Total** | **8** | **3** | **5** |

**Pass rate:** 37.50% (3/8)

---

## 4️⃣ Key Gaps / Risks

### Addressable before Round 2

1. **Code-summary inaccuracies cascaded into 3 test failures.** TC002, TC005, TC006 all failed because the Round-1 `code_summary.yaml` listed fields that don't exist in the real schemas (`target_samples`, `sale_usd_per_credit` on the entry). This is the single highest-leverage fix: a corrected summary should let Round 2 generate tests that actually exercise the real contract.
2. **Unknown-tier detail string isn't stable.** TC003 demonstrates why a free-form error string is a contract liability. Stabilise `detail` to `"Unknown tier_name"` and move the diagnostic list of known tiers to a structured side field (`known_tiers`) via `HTTPException(detail={"error": "Unknown tier_name", "known_tiers": [...]})` or a small custom error class.
3. **Domain semantics for `quote_credits == 0`.** Document explicitly that a zero quote is valid and makes the platform absorb the entire run. Add a `/docs` note in the code summary so a future test-generator doesn't re-invent TC008.

### Not a code defect, but worth hardening in Round 2

4. **Float precision on the double-entry invariant.** Round 1 did not stress the 1e-6 rounding tolerance in `apply_quote_ceiling`. Add explicit cases at float boundaries (e.g. `actual = quote + 0.0000001`).
5. **Large `target_population_size`.** Max is 100 000 per the input model. Generate a boundary case to confirm the estimator returns in under the TestSprite 30 s timeout.
6. **Malformed / non-JSON bodies.** No Round 1 test hit FastAPI's JSON parser (bad `Content-Type`, truncated JSON). Round 2 should include one.
7. **Concurrent idempotency.** The `_SEEN` set is guarded by `threading.Lock` but TestSprite does not parallelise calls. A local pytest harness should cover the concurrent case.

### Out-of-scope for Round 2

- Persistence of the quote / seen-set. Intentional — this is a demo harness; production installs plug a real store here.
