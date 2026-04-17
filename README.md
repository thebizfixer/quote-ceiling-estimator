# quote-ceiling-estimator

[![CI](https://github.com/thebizfixer/quote-ceiling-estimator/actions/workflows/ci.yml/badge.svg)](https://github.com/thebizfixer/quote-ceiling-estimator/actions/workflows/ci.yml)
[![License: Apache 2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/downloads/)
[![TestSprite](https://img.shields.io/badge/tested_with-TestSprite-purple.svg)](https://www.testsprite.com/hackathon-s2)

**Quote-as-ceiling billing for AI agent APIs that charge by the step.**
Pre-estimate cost, enforce it as a hard ceiling, absorb overruns on the platform's balance sheet — not the subscriber's invoice.

---

AI agent APIs bill by the step. Before your job dispatches, you don't know how many steps it will take — and neither does your user. This library enforces a simple contract:

> **The estimate shown before dispatch is the maximum ever charged. Overruns are absorbed by the platform, not passed to the user.**

It's a correctness guarantee for usage-metered APIs — not a suggestion, not a dashboard metric. A CI-enforced ceiling.

---

## Table of contents

- [The three invariants](#the-three-invariants)
- [Quickstart](#quickstart)
- [Architecture](#architecture)
- [When to use this](#when-to-use-this)
- [Three-phase rollout](#three-phase-rollout)
- [ASC 606 compliance](#asc-606-compliance)
- [Use in your product](#use-in-your-product)
- [Attribution](#attribution)

---

## The three invariants

Every call to `apply_quote_ceiling` proves, in code:

```text
1. Double-entry      billed_credits + platform_absorbed_credits == actual_credits
2. Ceiling           billed_credits <= quoted_credits
3. Idempotency       retries on the same run_id are a no-op
```

These are asserted at runtime (not just in tests), so a bug in the billing slice crashes loud in CI instead of silently overcharging a subscriber. **43 tests** pass on every push; two full rounds of [TestSprite](https://www.testsprite.com) AI test generation explored the API surface for missed edge cases.

## Quickstart

```bash
git clone https://github.com/thebizfixer/quote-ceiling-estimator.git
cd quote-ceiling-estimator
pip install -e ".[dev]"
pytest                          # 43 passed
uvicorn app.main:app --reload   # http://127.0.0.1:8000/docs
```

Estimate a run, then record actuals against the ceiling:

```bash
# 1. Get a quote (the ceiling)
curl -s -X POST http://127.0.0.1:8000/estimate \
  -H "Content-Type: application/json" \
  -d '{"target_population_size": 25, "channels": [{"slug":"wsj","category":"news"}], "tier_name": "Investigator"}'
# => {"credits": 5.0, "cost_usd": 0.0625, ...}

# 2. Record a run that overruns 3x
curl -s -X POST http://127.0.0.1:8000/run/record \
  -H "Content-Type: application/json" \
  -d '{"run_id":"demo-1","quote_credits":5.0,"actual_credits":15.0,"sale_usd_per_credit":0.0125}'
# => {"inserted": true, "entry": {
#      "billed_credits": 5.0,                  # capped at quote
#      "platform_absorbed_credits": 10.0,      # overrun absorbed
#      "platform_absorbed_usd": 0.125,         # accrued to platform
#      "enforced": true
#    }}
```

## Architecture

```mermaid
flowchart LR
    User[Subscriber] -->|1. target, channels, tier| Estimator["estimator.py<br/>estimate_snapshot_pipeline"]
    Estimator -->|2. SnapshotEstimate<br/>credits = CEILING| Quote[(Persisted<br/>quote)]
    Quote -->|3. run_id, quote| Agent[AI agent API<br/>step-billed]
    Agent -->|4. actual_credits| Ceiling["billing.py<br/>apply_quote_ceiling"]
    Ceiling -->|billed_credits<br/>≤ quoted_credits| Subscriber[(Invoice)]
    Ceiling -->|platform_absorbed_credits<br/>overrun| Platform[(Platform<br/>balance sheet)]
```

**Modules:**

| File | Role |
|------|------|
| `src/estimator_pkg/estimator.py` | `estimate_snapshot_pipeline` — deterministic pre-run quote |
| `src/estimator_pkg/billing.py` | `apply_quote_ceiling` — the three-invariant contract |
| `src/estimator_pkg/schemas.py` | `SnapshotEstimate`, `RunHistoryEntry` (Pydantic v2) |
| `src/estimator_pkg/sale_usd.py` | Subscriber's effective sales-price $/credit |
| `src/estimator_pkg/runtime_stats.py` | Thread-safe in-memory runtime stats (drop-in for a real DB) |
| `src/estimator_pkg/constants.py` | Tier configs, dispatch caps, step-cost rates |
| `src/estimator_pkg/flags.py` | Phase-gated rollout flags |
| `app/main.py` | FastAPI demo — `/estimate`, `/run/record`, `/health` |

## When to use this

Ordered most-specific-first — if any of these sound like you, drop this module in:

1. **AI agent APIs that charge by the step.** TinyFish, OpenAI Agents SDK, Anthropic tool use, Gemini function calls — any provider where you dispatch a job and pay for however many steps the model takes. You cannot give your user a predictable price without a ceiling on top.
2. **Usage-metered SaaS.** Any product where a backend call fan-outs to an unbounded number of downstream billable units.
3. **Per-run billing with SLA budgets.** Anywhere you've written "this run cost ~$X" in a product UI and don't want to be wrong.

## Three-phase rollout

The library ships **safe by default** (Phase 0, shadow mode) so you can flip it on production without breaking existing billing:

| Phase | Flag | Behavior |
|---|---|---|
| **0 — Shadow** (default) | all flags off | Quote is computed and persisted; nothing enforces it yet. Compare in logs. |
| **1 — Deadline** | `estimator_drive_deadline=True` | Orchestrator uses `pipeline_seconds × 1.05` as the wall-clock ceiling. |
| **2 — Billing** | `estimator_enforce_quote_ceiling=True` + `estimator_absorb_variance=True` | `billed_credits` capped at `quoted_credits`; overruns accrue to `platform_absorbed_credits` and `platform_absorbed_usd`. |

## ASC 606 compliance

The absorbed overrun is a **platform obligation** at the moment it accrues. See [`docs/BILLING_CONTROLS.md`](docs/BILLING_CONTROLS.md) for the revenue-recognition memo: the pattern is consistent with variable-consideration constraint under ASC 606 (IFRS 15 for non-US readers) — the platform recognizes revenue at the lower of quote or actual and books the remainder as a cost of goods sold, not a contra-revenue adjustment.

## Use in your product

This library is extracted from the production billing path of [**Sentimentary**](https://sentimentary.net) — sentiment research in minutes, not months. If you're shipping an AI-agent product and need predictable subscriber billing, either:

- **Lift the pattern** from this repo (Apache-2.0, commercial use OK, NOTICE attribution required), or
- **Talk to us** at [sentimentary.net](https://sentimentary.net) — we built the full orchestrator (estimator, ceiling, accrual, investor reconciliation) and will help you ship yours.

## Attribution

Originally built for [Sentimentary](https://sentimentary.net) by [Topher Ross](https://topherross.com) — sentiment research in minutes, not months.

Licensed under [Apache License 2.0](LICENSE). See [NOTICE](NOTICE).

---

> **Subfolder note.** This directory lives inside the Sentimentary monorepo and is published standalone to GitHub via `git subtree push --prefix=quote-ceiling-estimator public main`.
