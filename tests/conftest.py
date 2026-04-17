"""Shared pytest fixtures.

Adds ``src/`` to ``sys.path`` so tests import the in-tree package without
requiring ``pip install -e .`` — keeps the repo's "clone and test" loop
fast for TestSprite and contributors.
"""

from __future__ import annotations

import sys
from datetime import UTC, datetime
from pathlib import Path

_ROOT = Path(__file__).resolve().parent.parent
_SRC = _ROOT / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

import pytest  # noqa: E402


@pytest.fixture
def frozen_now() -> datetime:
    """Fixed UTC timestamp so estimator tests are byte-deterministic."""
    return datetime(2026, 4, 17, 0, 0, 0, tzinfo=UTC)


@pytest.fixture
def fresh_seen() -> set[str]:
    """Empty idempotency set for each test."""
    return set()
