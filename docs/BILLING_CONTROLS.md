# Billing Controls

> **Purpose.** Formalises the **quote-as-ceiling** financial control
> implemented by this library. Every subscriber-facing run carries a
> server-authoritative USD quote that becomes a binding ceiling on the
> invoice; any overrun is absorbed by the platform and reported separately.

## 1. Quote-as-ceiling contract

| Field | Produced by | Meaning |
|---|---|---|
| `SnapshotEstimate.credits` | `estimate_snapshot_pipeline` | The **ceiling** on billable credits for the entire run. |
| `SnapshotEstimate.cost_usd` | Same | Ceiling converted to **sales-price USD** via `sale_usd_per_credit`. Subscriber-facing. |
| `RunHistoryEntry.actual_credits` | Caller of `apply_quote_ceiling` | Raw credits consumed (observed upstream usage). |
| `RunHistoryEntry.billed_credits` | `apply_quote_ceiling` | `min(actual_credits, quoted_credits)` when enforcement is ON. Never exceeds quote. |
| `RunHistoryEntry.platform_absorbed_credits` | Same | `max(0, actual_credits - quoted_credits)`. Platform expense, not subscriber revenue. |
| `RunHistoryEntry.platform_absorbed_usd` | Same, × PAYG rate | USD form of the absorbed overrun. |
| `RunHistoryEntry.sale_basis_usd` | Same, via `sale_usd_per_credit` | Subscriber-facing burn — what the invoice shows. |

### The three invariants

Every call to `apply_quote_ceiling` proves, in code:

```
1. Double-entry      billed_credits + platform_absorbed_credits == actual_credits
2. Ceiling           billed_credits <= quoted_credits
3. Idempotency       retries on the same run_id are a no-op
```

Asserted at runtime (not just in tests). `tests/test_quote_ceiling.py` locks them in CI.

## 2. Rollout phases (flags default OFF)

| Phase | Flags | Billing behaviour |
|---|---|---|
| **Phase 0 — shadow mode** (default ship state) | `estimator_drive_deadline=False`, `estimator_enforce_quote_ceiling=False`, `estimator_absorb_variance=False`, `fast_mode_deadline_source="legacy"` | Estimator runs and persists the quote on every job, but legacy orchestrator math still governs deadlines and billing. No absorbed variance written. |
| **Phase 1 — deadline governance** | `estimator_drive_deadline=True`, `fast_mode_deadline_source="estimator"` | Orchestrator stops at `pipeline_seconds × 1.05`. Billing still legacy. |
| **Phase 2 — ceiling enforcement** | + `estimator_enforce_quote_ceiling=True`, `estimator_absorb_variance=True` | `billed_credits` capped at quote; variance accrues in `platform_absorbed_*`. Investor-grade control active. |

`src/estimator_pkg/flags.py` defines the flag dataclass and the
`phase_two_flags()` helper for deliberate opt-in.

## 3. Revenue recognition (ASC 606 / IFRS 15)

Revenue recognises as **usage occurs**, not when the quote is generated.
The `SnapshotEstimate` subdoc is an *offer* — no performance obligation
triggers until:

1. The subscriber accepts by dispatching the run (the platform creates the
   `run_id`).
2. `RunHistoryEntry` rows accrue as the upstream API returns usage. Each row
   crystallises a portion of the obligation
   (`billed_credits × sale_usd_per_credit`).
3. `platform_absorbed_usd` on the same row is a **contra-revenue** line: the
   platform's cost of honouring its own ceiling. Report alongside gross
   margin, not as a revenue offset, for investor clarity.

The **quote does not create deferred revenue** — it is a unilateral
performance obligation for the platform to deliver "up to N units at ≤ $X".
If the subscriber cancels pre-run, no revenue is recognised and no variance
is absorbed.

### GAAP presentation

- **Gross bookings** — sum of `sale_basis_usd` on all posted runs.
- **Absorbed variance** — sum of `platform_absorbed_usd` on the same runs.
  A COGS line in the income statement.
- **Net recognised revenue** — bookings, with the absorbed variance shown
  as a cost of service, **not** netted from revenue.

This separation preserves the top-line gross margin narrative while
disclosing platform-side exposure to mis-calibrated quotes.

## 4. Controls checklist (audit-ready)

| Control | Evidence |
|---|---|
| Every run has a quote produced before dispatch | `tests/test_estimator.py` |
| Billed credits never exceed the quote when flag is on | `tests/test_quote_ceiling.py::TestCeilingFires` |
| Double-entry invariant holds on every row | `tests/test_quote_ceiling.py::TestDoubleEntryInvariant` (parametrised across boundary cases) |
| Retries are idempotent by `run_id` | `tests/test_quote_ceiling.py::TestIdempotency` |
| Concurrent writes don't lose samples | `tests/test_runtime_stats.py::TestConcurrency` |
| Negative or malformed inputs rejected loudly | `tests/test_quote_ceiling.py::TestInputValidation` + API tests |

## 5. Metric definitions

- **Quote** — `SnapshotEstimate.credits` (and `.cost_usd`) at creation time.
- **Bill** — `sum(RunHistoryEntry.billed_credits)` × `sale_usd_per_credit`.
- **Burn** — subscriber-facing cumulative `sale_basis_usd` (synonym of Bill).
- **Absorbed** — `sum(RunHistoryEntry.platform_absorbed_credits)` × PAYG rate.
- **Drift** — `(actual - quote) / quote`. Operator alert trigger: 10%.
- **Unit-econ guard** — Absorbed / Billed by tier. Regression ceiling: 5%.
