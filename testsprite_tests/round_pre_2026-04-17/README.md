# TestSprite baseline — round_pre_2026-04-17 (quote-ceiling estimator slice)

Baseline companion to `backend/testsprite_tests/round_pre_2026-04-17/` for the
standalone quote-ceiling estimator project. See that folder for the full invocation
protocol.

## Run record

- **Git SHA under test:** `4541bd6cbb663d57fa2ec535b27582086323d97f`
- **Branch:** _fill at execution_
- **Date (UTC):** _fill at execution_
- **Environment:** local (estimator is a self-contained tool)
- **Operator:** _fill at execution_
- **Outcome:** _pass / fail per scenario_

## Scope

Regression-check the five estimator scenarios that generated the backend
quote-ceiling-estimator-sync requirements (see `round1/` and `round2/` in this
folder for scenario definitions and prior outcomes).

## TestSprite invocation (operator)

Use the existing `standard_prd.json` and `testsprite_backend_test_plan.json` at the
root of `quote-ceiling-estimator/testsprite_tests/`; run
`testsprite_generate_code_and_execute` against the estimator's local dev server.

## Retention

Do not delete this folder or prior `round1/` / `round2/` artifacts when the post-fix
regression run lands in `round_post_2026-04-17/`.
