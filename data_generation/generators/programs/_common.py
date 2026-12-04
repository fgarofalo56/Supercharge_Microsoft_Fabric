"""Shared helpers for the neutral synthetic program generators."""

from __future__ import annotations

import uuid
from datetime import date, datetime, timedelta
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import numpy as np


def guid(rng: np.random.Generator) -> str:
    """Return a v4-shaped GUID drawn from the seeded RNG (deterministic)."""
    return str(uuid.UUID(bytes=rng.bytes(16), version=4))


def window_days(start: datetime, end: datetime) -> list[date]:
    """Inclusive list of calendar days between ``start`` and ``end``."""
    first, last = start.date(), end.date()
    return [first + timedelta(days=i) for i in range((last - first).days + 1)]


def month_starts(start: datetime, end: datetime) -> list[date]:
    """First-of-month dates for every month touched by the window."""
    cur = date(start.year, start.month, 1)
    out: list[date] = []
    while cur <= end.date():
        out.append(cur)
        cur = date(cur.year + (cur.month == 12), cur.month % 12 + 1, 1)
    return out
