"""Synthetic IT-operations events for the VA real-time flagship demo.

All data is synthetic. Not an official U.S. Department of Veterans Affairs
system and not endorsed by VA.

Two modes share one event simulator:

* ``build`` -- batch parquet over a pinned window (2026-09-01 to 2026-09-30).
* ``iter_events`` -- replay/stream iterator with current timestamps for the
  Event Hubs producer; content is deterministic for a given seed.

Degradation episodes push the error rate above 5% for one service at one
facility so an "error rate above 5%" alert fires.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from collections.abc import Iterator

import numpy as np
import pandas as pd

# `datetime.UTC` is Python 3.11+ only; the lint target is still py310.
UTC = timezone.utc

KEY = "va_itops_events"
STEMS = ["bronze_va_itops_events"]
DEFAULT_COUNT = 50_000

WINDOW_START = datetime(2026, 9, 1, tzinfo=UTC)
WINDOW_END = datetime(2026, 9, 30, 23, 59, 59, tzinfo=UTC)

SERVICES = [
    "EHR",
    "Benefits Portal",
    "Claims Processing",
    "Pharmacy",
    "Scheduling",
    "Identity",
    "Telehealth",
    "Payments",
]
# Relative traffic weights and baseline median latency (ms) per service.
_SERVICE_WEIGHTS = np.array([0.24, 0.14, 0.12, 0.10, 0.14, 0.10, 0.10, 0.06])
_SERVICE_BASE_MS = np.array([180, 260, 420, 150, 200, 90, 320, 240])

REGIONS = ["Northeast", "Southeast", "Midwest", "South Central", "Mountain", "Pacific"]
FACILITY_IDS = [f"F{i:04d}" for i in range(1, 21)]
FACILITY_REGION = {fid: REGIONS[i % len(REGIONS)] for i, fid in enumerate(FACILITY_IDS)}

SEVERITIES = ["Info", "Warning", "Error", "Critical"]
ERROR_RATE_ALERT = 0.05

COLUMNS = [
    "event_id",
    "event_time",
    "service",
    "facility_id",
    "region",
    "severity",
    "latency_ms",
    "error_rate",
    "incident_flag",
]

# Per-event chance an episode starts, and its length in events.
_EPISODE_START_P = 1 / 500
_EPISODE_LEN = (80, 200)


def _iso(ts: datetime) -> str:
    return ts.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


def _simulate(rng: np.random.Generator) -> Iterator[dict[str, Any]]:
    """Yield events (without ``event_time``) forever; deterministic per rng."""
    probs = _SERVICE_WEIGHTS / _SERVICE_WEIGHTS.sum()
    ep_svc = ep_fac = -1
    ep_left = 0
    i = 0
    while True:
        if ep_left == 0 and rng.random() < _EPISODE_START_P:
            ep_svc = int(rng.choice(len(SERVICES), p=probs))
            ep_fac = int(rng.integers(len(FACILITY_IDS)))
            ep_left = int(rng.integers(*_EPISODE_LEN))
        svc = int(rng.choice(len(SERVICES), p=probs))
        fac = int(rng.integers(len(FACILITY_IDS)))
        degraded = False
        if ep_left > 0:
            ep_left -= 1
            # Most traffic during an episode hits the affected service/site.
            if rng.random() < 0.7:
                svc, fac, degraded = ep_svc, ep_fac, True
        latency = float(_SERVICE_BASE_MS[svc] * rng.lognormal(0.0, 0.45))
        if degraded:
            error_rate = float(rng.uniform(0.06, 0.35))
            latency *= float(rng.uniform(2.0, 6.0))
        else:
            error_rate = min(float(rng.beta(1.0, 60.0)), 0.045)
        if error_rate > 0.2:
            severity = "Critical"
        elif error_rate > ERROR_RATE_ALERT:
            severity = "Error"
        elif latency > 3 * _SERVICE_BASE_MS[svc] or error_rate > 0.03:
            severity = "Warning"
        else:
            severity = "Info"
        yield {
            "event_id": f"evt-{i:09d}",
            "service": SERVICES[svc],
            "facility_id": FACILITY_IDS[fac],
            "region": FACILITY_REGION[FACILITY_IDS[fac]],
            "severity": severity,
            "latency_ms": round(latency),
            "error_rate": round(error_rate, 4),
            "incident_flag": severity == "Critical",
        }
        i += 1


def iter_events(
    seed: int = 42,
    start: datetime | None = None,
    rate_per_sec: float = 5.0,
) -> Iterator[dict[str, Any]]:
    """Infinite replay iterator. Timestamps start at ``start`` (default: now,
    UTC) and advance ``1 / rate_per_sec`` per event; content depends on seed."""
    if rate_per_sec <= 0:
        raise ValueError("rate_per_sec must be positive")
    t0 = start or datetime.now(UTC)
    step = timedelta(seconds=1.0 / rate_per_sec)
    for n, ev in enumerate(_simulate(np.random.default_rng(seed))):
        out = {"event_id": ev.pop("event_id"), "event_time": _iso(t0 + n * step)}
        out.update(ev)
        yield out


def generate(seed: int = 42, records: int | None = None) -> pd.DataFrame:
    """Batch events over the pinned September 2026 window, sorted by time."""
    n = DEFAULT_COUNT if records is None else int(records)
    rng = np.random.default_rng(seed)
    span = (WINDOW_END - WINDOW_START).total_seconds()
    offsets = np.sort(rng.uniform(0, span, n))
    sim = _simulate(np.random.default_rng(seed + 1))
    rows = []
    for off in offsets:
        ev = next(sim)
        ts = WINDOW_START + timedelta(seconds=float(off))
        row = {"event_id": ev.pop("event_id"), "event_time": _iso(ts)}
        row.update(ev)
        rows.append(row)
    df = pd.DataFrame(rows, columns=COLUMNS)
    df["latency_ms"] = df["latency_ms"].astype("int64")
    df["error_rate"] = df["error_rate"].astype("float64")
    df["incident_flag"] = df["incident_flag"].astype(bool)
    return df


def build(
    output_dir: str | Path | None, seed: int = 42, records: int | None = None
) -> dict[str, pd.DataFrame]:
    """Return ``{stem: DataFrame}``; also write parquet when ``output_dir`` is set.

    The VA registry passes ``output_dir=None`` and lets ``generate.py`` write.
    """
    df = generate(seed=seed, records=records)
    if output_dir is not None:
        out = Path(output_dir)
        out.mkdir(parents=True, exist_ok=True)
        df.to_parquet(out / "bronze_va_itops_events.parquet", index=False)
    return {"bronze_va_itops_events": df}
