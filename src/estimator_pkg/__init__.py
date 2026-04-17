"""Quote-ceiling estimator package.

Implements the quote-as-ceiling billing pattern for AI agent APIs that
charge by the step. The pre-run cost estimate is a binding contract:
overruns are absorbed by the platform, not passed to the user.

Three invariants enforced in code and proven with CI:
    1. billed_credits + platform_absorbed_credits == actual_credits
    2. billed_credits <= quoted_credits
    3. Idempotent on run_id
"""

from estimator_pkg.billing import RunHistoryEntry, apply_quote_ceiling
from estimator_pkg.estimator import estimate_snapshot_pipeline, resolve_budget_headroom
from estimator_pkg.schemas import SnapshotEstimate, SnapshotPerAgentEstimate

__version__ = "0.1.0"

__all__ = [
    "RunHistoryEntry",
    "SnapshotEstimate",
    "SnapshotPerAgentEstimate",
    "__version__",
    "apply_quote_ceiling",
    "estimate_snapshot_pipeline",
    "resolve_budget_headroom",
]
