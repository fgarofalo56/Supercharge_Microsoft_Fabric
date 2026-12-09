"""Facility access-metrics generator driven by a REAL facility list.

Facilities are read from a CSV whose path is in env var ``VA_FACILITIES_CSV``.
Facilities are never invented: a missing env var or file is an error. Access
metrics are SYNTHETIC and flagged ``is_synthetic=True``.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from ..base_generator import BaseGenerator
from ._common import month_starts

ENV_VAR = "VA_FACILITIES_CSV"
FACILITY_COLUMNS = [
    "facility_id",
    "facility_name",
    "latitude",
    "longitude",
    "city",
    "state",
    "facility_type",
]
METRIC_COLUMNS = [
    "facility_id",
    "metric_month",
    "avg_wait_days_new",
    "avg_wait_days_established",
    "access_score",
    "appointment_volume",
    "is_synthetic",
]


class FacilitiesInputError(RuntimeError):
    """Raised when the real facility CSV is not configured or not usable."""


def load_facilities(path: str | os.PathLike[str] | None = None) -> pd.DataFrame:
    """Load the facility CSV from ``path`` or ``$VA_FACILITIES_CSV``."""
    raw = str(path) if path else os.environ.get(ENV_VAR, "")
    if not raw:
        raise FacilitiesInputError(
            f"{ENV_VAR} is not set. Point it at a CSV with columns "
            f"{','.join(FACILITY_COLUMNS)}; facilities are never invented."
        )
    p = Path(raw)
    if not p.is_file():
        raise FacilitiesInputError(f"{ENV_VAR} file not found: {p}")
    df = pd.read_csv(p, dtype={"facility_id": str})
    missing = [c for c in FACILITY_COLUMNS if c not in df.columns]
    if missing:
        raise FacilitiesInputError(f"{p} is missing required columns: {missing}")
    if df.empty:
        raise FacilitiesInputError(f"{p} contains no facility rows")
    return df[FACILITY_COLUMNS].reset_index(drop=True)


class VaAccessGenerator(BaseGenerator):
    """Passthrough facilities plus synthetic monthly access metrics."""

    def __init__(self, facilities_csv: str | os.PathLike[str] | None = None, **kw: Any):
        super().__init__(**kw)
        self.facilities = load_facilities(facilities_csv)

    def generate_record(self) -> dict[str, Any]:
        """Return one metric record (first facility, first month)."""
        return {str(k): v for k, v in self.generate_metrics().iloc[0].to_dict().items()}

    def generate_metrics(self) -> pd.DataFrame:
        rng = self.rng
        months = month_starts(self.start_date, self.end_date)
        rows = []
        for f in self.facilities.itertuples(index=False):
            base_new = float(rng.uniform(12, 45))
            base_est = float(rng.uniform(4, 18))
            base_vol = float(rng.uniform(800, 9000))
            drift = float(rng.uniform(-0.02, 0.02))
            for i, m in enumerate(months):
                wait_new = max(1.0, base_new * (1 + drift * i) + rng.normal(0, 1.5))
                wait_est = max(1.0, base_est * (1 + drift * i) + rng.normal(0, 0.8))
                score = float(
                    np.clip(
                        100 - 1.2 * wait_new - 1.5 * wait_est + rng.normal(0, 2), 0, 100
                    )
                )
                rows.append(
                    {
                        "facility_id": f.facility_id,
                        "metric_month": m,
                        "avg_wait_days_new": round(wait_new, 1),
                        "avg_wait_days_established": round(wait_est, 1),
                        "access_score": round(score, 1),
                        "appointment_volume": int(base_vol * rng.uniform(0.9, 1.1)),
                        "is_synthetic": True,
                    }
                )
        return pd.DataFrame(rows, columns=METRIC_COLUMNS)

    def generate_all(self, n: int | None = None) -> dict[str, pd.DataFrame]:
        """Return both tables (``n`` is ignored: one row per CSV facility)."""
        return {
            "bronze_va_facilities": self.facilities.copy(),
            "bronze_va_access_metrics": self.generate_metrics(),
        }
