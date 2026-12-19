"""Rules for the smart hot cache part (PUBLIC PREVIEW row).

LOCAL SIMULATION - not executed in Fabric.
intel-eventhouse-smart-query-acceleration is public preview; the Learn article
says so in its title and a warning.

Source (read 2026-12-19): https://learn.microsoft.com/kusto/management/smart-hot-cache?view=microsoft-fabric
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

LEARN_URL = (
    "https://learn.microsoft.com/kusto/management/smart-hot-cache?view=microsoft-fabric"
)
LEARN_READ_ON = "2026-12-19"
SECONDS_PER_HOUR = 3600
SECONDS_PER_DAY = 86400
WINDOW_DAYS = 7
PERCENTILE = 95
MIN_HOT_FLOOR_SECONDS = SECONDS_PER_DAY
PROFILES = ("Performance", "Cost")
DEFAULT_PROFILE = "Performance"
_SPAN = re.compile(r"^(\d+)\.(\d{2}):(\d{2}):(\d{2})$")


def parse_timespan(text: str) -> int:
    """Parse ``d.hh:mm:ss`` (the only format the demo accepts) into seconds."""
    m = _SPAN.match(text)
    if m is None:
        raise ValueError(f"not a d.hh:mm:ss timespan: {text!r}")
    d, h, mi, s = (int(g) for g in m.groups())
    return ((d * 24 + h) * 60 + mi) * 60 + s


def format_timespan(seconds: int) -> str:
    days, rest = divmod(seconds, SECONDS_PER_DAY)
    return f"{days}.{rest // 3600:02d}:{rest % 3600 // 60:02d}:{rest % 60:02d}"


def policy_problems(policy: dict[str, Any]) -> list[str]:
    """Reasons a smart hot cache policy is rejected (empty list means accepted)."""
    problems: list[str] = []
    if not policy.get("IsEnabled"):
        problems.append("the policy must be enabled")
    if "Hot" in policy:
        problems.append("do not specify Hot; the system manages it")
    profile = policy.get("Profile", DEFAULT_PROFILE)
    if profile not in PROFILES:
        problems.append(f"Profile must be one of {PROFILES}; Learn lists no other")
    for name in ("MinHot", "MaxHot"):
        if name not in policy:
            problems.append(f"{name} is required; set MinHot and MaxHot together")
    if problems:
        return problems
    try:
        low, high = parse_timespan(policy["MinHot"]), parse_timespan(policy["MaxHot"])
    except ValueError as exc:
        return [str(exc)]
    if low < MIN_HOT_FLOOR_SECONDS:
        problems.append("MinHot must be at least one day")
    if low > high:
        problems.append("MinHot must be less than or equal to MaxHot")
    elif low == high:
        problems.append(
            "equal MinHot and MaxHot mean a static Hot period; smart hot cache is not enabled"
        )
    return problems


def nearest_rank(values: list[int], percentile: int = PERCENTILE) -> int:
    """Nearest-rank percentile (a demo assumption: Learn names no method)."""
    if not values:
        raise ValueError("no values")
    ordered = sorted(values)
    rank = -(-percentile * len(ordered) // 100)
    return ordered[max(rank, 1) - 1]


@dataclass(frozen=True)
class HotDecision:
    """One daily adjustment."""

    p95_seconds: int | None
    hot_seconds: int
    reason: str


def choose_hot(
    policy: dict[str, Any],
    daily_lookbacks_hours: list[list[int]],
    current_hot_seconds: int | None = None,
) -> HotDecision:
    """Pick Hot from seven days of query lookbacks (hours), clamped to the range."""
    problems = policy_problems(policy)
    if problems:
        raise ValueError("; ".join(problems))
    if len(daily_lookbacks_hours) != WINDOW_DAYS:
        raise ValueError(f"need exactly {WINDOW_DAYS} days of lookbacks")
    low, high = parse_timespan(policy["MinHot"]), parse_timespan(policy["MaxHot"])
    pooled = [h * SECONDS_PER_HOUR for day in daily_lookbacks_hours for h in day]
    if not pooled:
        if policy.get("Profile", DEFAULT_PROFILE) == "Cost":
            return HotDecision(None, low, "no signal, Cost profile: MinHot")
        return HotDecision(
            None,
            low if current_hot_seconds is None else current_hot_seconds,
            "no signal, Performance profile: keep current Hot",
        )
    p95 = nearest_rank(pooled)
    hot = min(max(p95, low), high)
    if hot == p95:
        why = "P95 is inside the range"
    elif hot == low:
        why = "P95 is below MinHot: clamped up to MinHot"
    else:
        why = "P95 is above MaxHot: clamped down to MaxHot"
    return HotDecision(p95, hot, why)
