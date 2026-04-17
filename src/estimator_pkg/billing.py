"""The quote-ceiling contract — the core of this library.

Tight extraction of the billing slice from a production ``_append_run_history``
orchestrator routine. Deliberately excludes metering, telemetry, user
lookups, tier resolution, and retention math — those are side concerns of
the caller, not the ceiling contract.

Three invariants, all asserted in code:

    1. Double-entry      : billed_credits + platform_absorbed_credits == actual_credits
    2. Ceiling           : billed_credits <= quoted_credits
    3. Idempotency       : apply_quote_ceiling is safe to retry on the same run_id
"""

from __future__ import annotations

from estimator_pkg.schemas import RunHistoryEntry


def apply_quote_ceiling(
    *,
    quote_credits: float,
    actual_credits: float,
    run_id: str,
    seen: set[str],
    sale_usd_per_credit: float,
) -> tuple[RunHistoryEntry | None, bool]:
    """Apply the quote ceiling and produce a ledger-style ``RunHistoryEntry``.

    Parameters
    ----------
    quote_credits
        The pre-run quote's ``credits`` field — the contractual ceiling.
    actual_credits
        Observed credits consumed by the run (from the upstream API).
    run_id
        Stable identifier for this run. Used as the idempotency key.
    seen
        A set of previously-recorded run ids. The caller owns this set
        (Redis set, database unique index, in-memory dict, ...); the
        function reads and updates it atomically within the caller's
        critical section.
    sale_usd_per_credit
        Subscriber's effective sales-price USD per credit, used to convert
        the absorbed-credit overrun into a USD accrual on the platform
        balance sheet.

    Returns
    -------
    tuple[RunHistoryEntry | None, bool]
        ``(entry, inserted)``.
        ``inserted = False`` and ``entry = None`` when ``run_id`` is already
        in ``seen`` — the retry was suppressed (invariant 3).
        ``inserted = True`` with a fully-populated entry on the first call.

    Raises
    ------
    ValueError
        If any input is negative.
    AssertionError
        If the double-entry invariant fails after computation. This is a
        programming error and should never fire.
    """
    if quote_credits < 0:
        raise ValueError("quote_credits must be >= 0")
    if actual_credits < 0:
        raise ValueError("actual_credits must be >= 0")
    if sale_usd_per_credit < 0:
        raise ValueError("sale_usd_per_credit must be >= 0")
    if not run_id:
        raise ValueError("run_id is required for idempotency")

    if run_id in seen:
        return (None, False)

    q = float(quote_credits)
    a = float(actual_credits)

    if a > q:
        billed = q
        absorbed = round(a - q, 6)
        enforced = True
    else:
        billed = a
        absorbed = 0.0
        enforced = False

    # Invariant 1 — double-entry. Round to kill float drift before compare.
    assert round(billed + absorbed, 6) == round(a, 6), (
        f"double-entry violated: billed={billed} absorbed={absorbed} actual={a}"
    )
    # Invariant 2 — ceiling.
    assert billed <= q, (
        f"ceiling violated: billed={billed} > quote={q}"
    )

    absorbed_usd = round(absorbed * float(sale_usd_per_credit), 4)
    sale_basis_usd = round(billed * float(sale_usd_per_credit), 4)

    entry = RunHistoryEntry(
        run_id=run_id,
        quoted_credits=round(q, 4),
        actual_credits=round(a, 4),
        billed_credits=round(billed, 4),
        platform_absorbed_credits=round(absorbed, 4),
        platform_absorbed_usd=absorbed_usd,
        sale_basis_usd=sale_basis_usd,
        enforced=enforced,
    )

    seen.add(run_id)
    return (entry, True)
