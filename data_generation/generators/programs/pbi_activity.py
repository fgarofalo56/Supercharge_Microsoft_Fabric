"""Power BI activity-log and capacity-timepoint generator (synthetic, neutral).

Column names/casing follow the Power BI activity log and the Fabric Capacity
Metrics app shape and are part of the contract with downstream notebooks.
Active users grow across the window (adoption trend).
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from ..base_generator import BaseGenerator
from ._common import guid

ACTIVITY_COLUMNS = [
    "Id",
    "RecordType",
    "CreationTime",
    "Operation",
    "UserId",
    "Activity",
    "ItemName",
    "WorkSpaceName",
    "WorkspaceId",
    "CapacityId",
    "CapacityName",
    "ArtifactId",
    "ArtifactKind",
    "DatasetName",
    "ReportName",
    "ConsumptionMethod",
    "DistributionMethod",
    "IsSuccess",
]
TIMEPOINT_COLUMNS = [
    "Timepoint",
    "Workspace",
    "ItemKind",
    "ItemName",
    "Operation",
    "User",
    "DurationSeconds",
    "TotalCUSeconds",
    "TimepointCUSeconds",
    "ThrottlingSeconds",
    "PctOfBaseCapacity",
]

TIMEPOINT_SECONDS = 30
F64_CUS = 64
BASE_CU_PER_TIMEPOINT = F64_CUS * TIMEPOINT_SECONDS  # 1,920
CAPACITY_NAME = "Example-F64-Capacity"
NUM_USERS = 150
RECORD_TYPE_POWERBI_AUDIT = 20

WORKSPACES = (
    "Sales Analytics",
    "Operations Hub",
    "Finance Reporting",
    "Customer Insights",
    "Executive Dashboards",
    "Data Science Lab",
)
# operation -> (weight, artifact kind)
OPERATIONS = {
    "ViewReport": (0.52, "Report"),
    "ViewDashboard": (0.14, "Dashboard"),
    "ExportReport": (0.06, "Report"),
    "ShareReport": (0.04, "Report"),
    "CreateReport": (0.04, "Report"),
    "EditReport": (0.04, "Report"),
    "RefreshDataset": (0.12, "Dataset"),
    "CreateDataset": (0.02, "Dataset"),
    "AnalyzeInExcel": (0.02, "Dataset"),
}
CONSUMPTION = ("Power BI Web", "Power BI Desktop", "Power BI Mobile", "Excel")
DISTRIBUTION = ("Workspace", "App", "Direct Share", "Embedded")
ITEMS_PER_WORKSPACE = 4


class PbiActivityGenerator(BaseGenerator):
    """Generate ``bronze_pbi_activity_events`` and ``bronze_pbi_capacity_timepoints``."""

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        rng = self.rng
        self._capacity_id = guid(rng)
        self._users = [f"user{i + 1:03d}@contoso.example" for i in range(NUM_USERS)]
        self._workspaces = [(guid(rng), name) for name in WORKSPACES]
        self._items: list[dict[str, str]] = []
        for wid, wname in self._workspaces:
            tag = wname.split()[0]
            for j in range(ITEMS_PER_WORKSPACE):
                self._items.append(
                    {
                        "workspace_id": wid,
                        "workspace_name": wname,
                        "artifact_id": guid(rng),
                        "report": f"{tag} Report {j + 1}",
                        "dataset": f"{tag} Model {j % 2 + 1}",
                        "dashboard": f"{tag} Dashboard {j + 1}",
                    }
                )

    def generate_record(self) -> dict[str, Any]:
        """Return one activity event."""
        return {str(k): v for k, v in self.generate_events(1).iloc[0].to_dict().items()}

    def generate_events(self, n: int) -> pd.DataFrame:
        rng = self.rng
        n = max(1, n)
        span = max(1, int((self.end_date - self.start_date).total_seconds()))
        day_start = self.start_date.replace(hour=0, minute=0, second=0, microsecond=0)
        n_days = max(1, (self.end_date - day_start).days + 1)
        # Event volume ramps up over the window.
        day_w = 1 + 2.0 * np.arange(n_days) / max(1, n_days - 1)
        day_idx = rng.choice(n_days, size=n, p=day_w / day_w.sum())
        secs = rng.integers(8 * 3600, 18 * 3600, size=n)
        times = pd.to_datetime(day_start) + pd.to_timedelta(
            day_idx * 86400 + secs, unit="s"
        )
        times_s = pd.Series(times)
        lo, hi = pd.Timestamp(self.start_date), pd.Timestamp(self.end_date)
        times_s = times_s.mask(times_s < lo, lo).mask(times_s > hi, hi)
        # Active user pool widens linearly: 20% of users on day 0 -> 100% at end.
        frac = 0.2 + 0.8 * day_idx / max(1, n_days - 1)
        pool = np.maximum(3, np.ceil(frac * NUM_USERS).astype(int))
        user_idx = np.floor(rng.random(n) * pool).astype(int)
        ops = list(OPERATIONS)
        op_w = np.array([OPERATIONS[o][0] for o in ops])
        op_choice = rng.choice(len(ops), size=n, p=op_w / op_w.sum())
        item_idx = rng.integers(0, len(self._items), size=n)
        consumption = rng.choice(CONSUMPTION, size=n, p=[0.7, 0.12, 0.13, 0.05])
        distribution = rng.choice(DISTRIBUTION, size=n, p=[0.35, 0.4, 0.2, 0.05])
        ok = rng.random(n) < 0.985
        del span
        rows = []
        for k in range(n):
            op = ops[int(op_choice[k])]
            kind = OPERATIONS[op][1]
            it = self._items[int(item_idx[k])]
            dataset = it["dataset"]
            report = it["report"] if kind == "Report" else None
            item_name = {
                "Report": it["report"],
                "Dashboard": it["dashboard"],
                "Dataset": dataset,
            }[kind]
            rows.append(
                {
                    "Id": guid(rng),
                    "RecordType": RECORD_TYPE_POWERBI_AUDIT,
                    "CreationTime": times_s[k],
                    "Operation": op,
                    "UserId": self._users[int(user_idx[k])],
                    "Activity": op,
                    "ItemName": item_name,
                    "WorkSpaceName": it["workspace_name"],
                    "WorkspaceId": it["workspace_id"],
                    "CapacityId": self._capacity_id,
                    "CapacityName": CAPACITY_NAME,
                    "ArtifactId": it["artifact_id"],
                    "ArtifactKind": kind,
                    "DatasetName": dataset,
                    "ReportName": report,
                    "ConsumptionMethod": str(consumption[k]),
                    "DistributionMethod": str(distribution[k]),
                    "IsSuccess": bool(ok[k]),
                }
            )
        df = pd.DataFrame(rows, columns=ACTIVITY_COLUMNS)
        return df.sort_values("CreationTime", kind="stable").reset_index(drop=True)

    def generate_timepoints(self, n: int) -> pd.DataFrame:
        rng = self.rng
        n = max(1, n)
        total_tp = max(
            1,
            int((self.end_date - self.start_date).total_seconds() // TIMEPOINT_SECONDS),
        )
        # Business-hours weighting by rejection-free draw: pick a day then an hour.
        day_start = self.start_date.replace(hour=0, minute=0, second=0, microsecond=0)
        n_days = max(1, (self.end_date - day_start).days + 1)
        days = rng.integers(0, n_days, size=n)
        tp_in_day = rng.integers(8 * 120, 18 * 120, size=n)
        base = pd.Timestamp(day_start)
        tps = base + pd.to_timedelta(days * 86400 + tp_in_day * TIMEPOINT_SECONDS, "s")
        tps_s = pd.Series(tps)
        end_ts = pd.Timestamp(self.end_date)
        tps_s = tps_s.mask(tps_s > end_ts, end_ts)
        tps = pd.DatetimeIndex(tps_s).floor(f"{TIMEPOINT_SECONDS}s")
        del total_tp
        kinds = ["Report", "Dataset", "Dataset", "Dashboard"]
        kind_ops = {
            "Report": ["Query", "Render", "Export"],
            "Dataset": ["Refresh", "Query"],
            "Dashboard": ["Render"],
        }
        rows = []
        for k in range(n):
            kind = kinds[int(rng.integers(len(kinds)))]
            ops = kind_ops[kind]
            op = ops[int(rng.integers(len(ops)))]
            it = self._items[int(rng.integers(len(self._items)))]
            duration = float(
                rng.gamma(2.0, 4.0) if op != "Refresh" else rng.gamma(3.0, 40.0)
            )
            total_cu = round(duration * float(rng.uniform(2, 14)), 3)
            tp_cu = round(
                min(total_cu, float(rng.uniform(0.4, 1.0)) * total_cu)
                if op == "Refresh"
                else total_cu,
                3,
            )
            if rng.random() < 0.01:  # rare spike
                tp_cu = round(tp_cu * float(rng.uniform(8, 20)), 3)
                total_cu = max(total_cu, tp_cu)
            pct = tp_cu / BASE_CU_PER_TIMEPOINT * 100
            rows.append(
                {
                    "Timepoint": tps[k],
                    "Workspace": it["workspace_name"],
                    "ItemKind": kind,
                    "ItemName": {
                        "Report": it["report"],
                        "Dashboard": it["dashboard"],
                        "Dataset": it["dataset"],
                    }[kind],
                    "Operation": op,
                    "User": self._users[int(rng.integers(NUM_USERS))],
                    "DurationSeconds": round(duration, 2),
                    "TotalCUSeconds": total_cu,
                    "TimepointCUSeconds": tp_cu,
                    "ThrottlingSeconds": float(round(rng.uniform(1, 30), 1))
                    if pct > 60
                    else 0.0,
                    "PctOfBaseCapacity": pct,
                }
            )
        df = pd.DataFrame(rows, columns=TIMEPOINT_COLUMNS)
        return df.sort_values("Timepoint", kind="stable").reset_index(drop=True)

    def generate_all(self, n: int) -> dict[str, pd.DataFrame]:
        """Generate both tables; ``n`` is the number of activity events."""
        return {
            "bronze_pbi_activity_events": self.generate_events(n),
            "bronze_pbi_capacity_timepoints": self.generate_timepoints(max(10, n // 2)),
        }
