# Changelog

All notable changes to `quote-ceiling-estimator` are documented here.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/)
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] — 2026-04-17

### Added

- Initial extraction from Sentimentary production:
  - `apply_quote_ceiling` — the three-invariant billing contract
  - `estimate_snapshot_pipeline` — deterministic pre-run cost estimator
  - `SnapshotEstimate`, `SnapshotPerAgentEstimate`, `RunHistoryEntry` — Pydantic v2 schemas
  - Thread-safe in-memory `runtime_stats` stub (drop-in for Mongo/Redis)
  - `sale_usd_per_credit` resolver for subscriber-effective pricing
  - Phase-gated `FeatureFlags` (Phase 0 / 1 / 2 rollout)
- FastAPI demo API (`/estimate`, `/run/record`, `/health`, test-only `/reset`)
  on port 8000
- 59-test pytest suite covering all three invariants, input validation,
  float-precision boundaries, concurrent idempotency, max-target boundary,
  malformed JSON, and the full HTTP surface
- Stable unknown-tier error contract: `detail == "Unknown tier_name"` with
  diagnostic context in an `X-Known-Tiers` response header
- GitHub Actions CI (Python 3.11, 3.12)
- TestSprite Round 1 (3/8 passing — baseline exploration) and Round 2
  (10/10 passing — 100% after contract fixes) artifacts under
  `testsprite_tests/round1/` and `testsprite_tests/round2/`
- `docs/BILLING_CONTROLS.md` — ASC 606 revenue-recognition memo

[0.1.0]: https://github.com/thebizfixer/quote-ceiling-estimator/releases/tag/v0.1.0
