"""FastAPI demo — exercises the estimator + quote-ceiling end-to-end.

Three routes, exactly the contract TestSprite will explore:

  GET  /health           : liveness probe.
  POST /estimate         : compute a quote given target, channels, tier.
  POST /run/record       : record a run's actual credits; apply ceiling.

Deliberately minimal. This is a demo harness, not a production service.
"""

from __future__ import annotations

import sys
import threading
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict, Field

_SRC = Path(__file__).resolve().parent.parent / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from estimator_pkg.billing import apply_quote_ceiling  # noqa: E402
from estimator_pkg.constants import TIER_CONFIGS  # noqa: E402
from estimator_pkg.estimator import estimate_snapshot_pipeline  # noqa: E402
from estimator_pkg.runtime_stats import load_stats_docs_sync  # noqa: E402
from estimator_pkg.sale_usd import sale_usd_per_credit  # noqa: E402
from estimator_pkg.schemas import RunHistoryEntry, SnapshotEstimate  # noqa: E402

app = FastAPI(
    title="quote-ceiling-estimator demo",
    description=(
        "Demo API for the quote-as-ceiling billing pattern. The estimate "
        "returned from /estimate is a binding contract — /run/record will "
        "never bill above it."
    ),
    version="0.1.0",
)

# Concurrent request safety for the per-process idempotency set + quote cache.
_LOCK = threading.Lock()
_SEEN: set[str] = set()
_QUOTE_CACHE: dict[str, SnapshotEstimate] = {}


class ChannelIn(BaseModel):
    model_config = ConfigDict(extra="allow")
    slug: str
    category: str | None = None


class EstimateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    target_population_size: int = Field(ge=1, le=100_000)
    channels: list[ChannelIn] = Field(default_factory=list)
    custom_url_count: int = Field(default=0, ge=0, le=1_000)
    tier_name: str = Field(default="Curious")


class RecordRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    run_id: str = Field(min_length=1, max_length=200)
    quote_credits: float = Field(ge=0.0)
    actual_credits: float = Field(ge=0.0)
    sale_usd_per_credit: float = Field(ge=0.0, le=10.0)


class RecordResponse(BaseModel):
    inserted: bool
    entry: RunHistoryEntry | None


class HealthResponse(BaseModel):
    status: str
    version: str
    seen_count: int
    cached_quotes: int


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    with _LOCK:
        return HealthResponse(
            status="ok",
            version="0.1.0",
            seen_count=len(_SEEN),
            cached_quotes=len(_QUOTE_CACHE),
        )


@app.post("/estimate", response_model=SnapshotEstimate)
def estimate(req: EstimateRequest) -> SnapshotEstimate:
    tier = TIER_CONFIGS.get(req.tier_name)
    if tier is None:
        raise HTTPException(
            status_code=400,
            detail="Unknown tier_name",
            headers={"x-known-tiers": ",".join(sorted(TIER_CONFIGS))},
        )

    sale_rate = sale_usd_per_credit(
        tier_name=req.tier_name,
        credits_per_cycle=int(tier["credits_per_cycle"]),
        sale_price_usd_monthly=float(tier["sale_price_usd_monthly"]),
    )
    est = estimate_snapshot_pipeline(
        target_population_size=req.target_population_size,
        channels=[c.model_dump() for c in req.channels],
        custom_url_count=req.custom_url_count,
        tier_name=req.tier_name,
        tier_steps_per_agent=int(tier["steps_per_agent"]),
        tier_step_rate_usd=0.015,
        sale_usd_per_credit=sale_rate,
        stats_docs=load_stats_docs_sync(),
    )
    return est


@app.post("/run/record", response_model=RecordResponse)
def record(req: RecordRequest) -> RecordResponse:
    with _LOCK:
        try:
            entry, inserted = apply_quote_ceiling(
                quote_credits=req.quote_credits,
                actual_credits=req.actual_credits,
                run_id=req.run_id,
                seen=_SEEN,
                sale_usd_per_credit=req.sale_usd_per_credit,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
    return RecordResponse(inserted=inserted, entry=entry)


@app.post("/reset", include_in_schema=False)
def reset_state() -> dict[str, Any]:
    """Test-only — wipe the per-process idempotency set + quote cache."""
    with _LOCK:
        _SEEN.clear()
        _QUOTE_CACHE.clear()
    return {"status": "ok"}
