"""Thread-safe in-memory ``runtime_stats`` store for the demo/tests.

Stubs the production Motor/PyMongo ``snapshot_runtime_stats`` collection.
Keeps the public function names identical so the estimator and billing
modules stay drop-in compatible.

TestSprite will hit the demo API concurrently — a naked ``list.append``
races, so the module-level mapping is guarded by ``threading.Lock``.
"""

from __future__ import annotations

import threading
from typing import Any

# Bucket key: (channel_category, pipeline_kind, target_size_bucket, tier)
_BucketKey = tuple[str, str, str, str]

_LOCK = threading.Lock()
_STATS: dict[_BucketKey, dict[str, Any]] = {}


def _key(
    channel_category: str, pipeline_kind: str, target_size_bucket: str, tier: str
) -> _BucketKey:
    return (channel_category, pipeline_kind, target_size_bucket, tier)


def record_run_sample_sync(
    *,
    channel_category: str,
    pipeline_kind: str,
    target_size_bucket: str,
    tier: str,
    p50_seconds: float,
    stats_version: str = "rolling_v1",
) -> None:
    """Record one run's observed p50 seconds into the rolling bucket.

    Replaces the production Mongo upsert; demo uses an exponential-moving-
    average approximation so repeated calls converge on steady-state p50.
    """
    k = _key(channel_category, pipeline_kind, target_size_bucket, tier)
    with _LOCK:
        existing = _STATS.get(k)
        if existing is None:
            _STATS[k] = {
                "channel_category": channel_category,
                "pipeline_kind": pipeline_kind,
                "target_size_bucket": target_size_bucket,
                "tier": tier,
                "p50_seconds": float(p50_seconds),
                "stats_version": stats_version,
                "sample_count": 1,
            }
            return
        alpha = 0.2
        existing["p50_seconds"] = round(
            alpha * float(p50_seconds) + (1 - alpha) * float(existing["p50_seconds"]),
            3,
        )
        existing["sample_count"] = int(existing.get("sample_count", 0)) + 1
        existing["stats_version"] = stats_version


def load_stats_docs_sync() -> list[dict[str, Any]]:
    """Return a snapshot of every known bucket as a list of plain dicts.

    Matches the shape consumed by
    ``estimator.estimate_snapshot_pipeline(stats_docs=...)``.
    """
    with _LOCK:
        return [dict(v) for v in _STATS.values()]


def reset_for_tests() -> None:
    """Clear all in-memory state. Test-only."""
    with _LOCK:
        _STATS.clear()
