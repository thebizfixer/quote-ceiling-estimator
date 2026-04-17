"""Sales-price $/credit resolver — subscriber's effective rate per agent step.

Extracted from the production usage ledger. Reusable: pass any limits-like
object carrying ``credits_per_cycle`` and ``sale_price_usd_monthly``.
"""

from __future__ import annotations

from typing import Any, Protocol

from estimator_pkg.constants import PAYG_USD_PER_CREDIT


class TierLimits(Protocol):
    credits_per_cycle: int
    sale_price_usd_monthly: float


def sale_usd_per_credit(
    *,
    tier_name: str,
    credits_per_cycle: int,
    sale_price_usd_monthly: float,
) -> float:
    """Return the subscriber's effective sales-price USD per credit.

    Falls back to the list (PAYG) rate when the tier is free/promo or
    lacks a sales price, so subscriber-facing burn never drops below the
    ledger's retail basis. Rounds to 6 decimal places to suppress float
    drift in downstream USD computations.
    """
    _ = tier_name
    if credits_per_cycle <= 0 or sale_price_usd_monthly <= 0:
        return PAYG_USD_PER_CREDIT
    return round(float(sale_price_usd_monthly) / float(credits_per_cycle), 6)


def sale_usd_per_credit_from_limits(limits: Any) -> float:
    """Convenience wrapper that accepts a limits-like dict or object."""
    if isinstance(limits, dict):
        name = str(limits.get("tier_name") or limits.get("name") or "")
        cpc = int(limits.get("credits_per_cycle") or 0)
        price = float(limits.get("sale_price_usd_monthly") or 0.0)
    else:
        name = str(getattr(limits, "tier_name", "") or getattr(limits, "name", "") or "")
        cpc = int(getattr(limits, "credits_per_cycle", 0) or 0)
        price = float(getattr(limits, "sale_price_usd_monthly", 0.0) or 0.0)
    return sale_usd_per_credit(
        tier_name=name, credits_per_cycle=cpc, sale_price_usd_monthly=price
    )
