"""Tests for the Power BI activity / capacity generator."""

from __future__ import annotations

from datetime import datetime

import pandas as pd
import pytest

from data_generation.generators.programs.pbi_activity import PbiActivityGenerator

START, END = datetime(2026, 1, 1), datetime(2026, 3, 31)

ACTIVITY_COLS = [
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
TIMEPOINT_COLS = [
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


def _gen() -> dict[str, pd.DataFrame]:
    return PbiActivityGenerator(seed=42, start_date=START, end_date=END).generate_all(
        8_000
    )


@pytest.fixture(scope="module")
def frames() -> dict[str, pd.DataFrame]:
    return _gen()


def test_exact_columns(frames: dict[str, pd.DataFrame]) -> None:
    assert list(frames["bronze_pbi_activity_events"].columns) == ACTIVITY_COLS
    assert list(frames["bronze_pbi_capacity_timepoints"].columns) == TIMEPOINT_COLS


def test_activity_values(frames: dict[str, pd.DataFrame]) -> None:
    ev = frames["bronze_pbi_activity_events"]
    assert {"ViewReport", "ViewDashboard", "ExportReport", "RefreshDataset"} <= set(
        ev["Operation"]
    )
    assert ev["UserId"].str.endswith("@contoso.example").all()
    assert ev["Id"].is_unique


def test_adoption_grows(frames: dict[str, pd.DataFrame]) -> None:
    ev = frames["bronze_pbi_activity_events"]
    month = pd.to_datetime(ev["CreationTime"]).dt.month
    users = ev.groupby(month)["UserId"].nunique()
    assert users.loc[3] > users.loc[1]


def test_pct_of_base_capacity(frames: dict[str, pd.DataFrame]) -> None:
    tp = frames["bronze_pbi_capacity_timepoints"]
    expected = tp["TimepointCUSeconds"] / 1920 * 100
    assert (tp["PctOfBaseCapacity"] - expected).abs().max() < 1e-9
    assert 64 * 30 == 1920


def test_determinism(frames: dict[str, pd.DataFrame]) -> None:
    again = _gen()
    for k in frames:
        pd.testing.assert_frame_equal(frames[k], again[k])
