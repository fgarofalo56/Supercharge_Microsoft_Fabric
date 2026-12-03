"""Tests for the synthetic VA acquisition and supply-chain generator."""

from __future__ import annotations

import pandas as pd
import pytest

from generators.va import VA_BUILDERS, _dims
from generators.va import acquisition_supply as aq

N = 8_000


@pytest.fixture(scope="module")
def frames() -> dict[str, pd.DataFrame]:
    return aq.build(None, 42, N)


@pytest.fixture(scope="module")
def delivered(frames) -> pd.DataFrame:
    o = frames["bronze_va_acq_orders"]
    d = o[o["order_status"] == "Delivered"].copy()
    d["delay"] = (
        pd.to_datetime(d["delivered_date"]) - pd.to_datetime(d["promised_date"])
    ).dt.days
    d["late"] = d["delay"] > 0
    return d


def test_registry_attrs():
    assert aq.KEY == "va_acquisition"
    assert all(s.startswith("bronze_va_acq_") for s in aq.STEMS)
    assert 0 < aq.DEFAULT_COUNT <= 500_000
    assert "va_acquisition" in VA_BUILDERS


def test_keys_match_stems(frames):
    assert sorted(frames) == sorted(aq.STEMS)


def test_deterministic(frames):
    again = aq.build(None, 42, N)
    for stem in aq.STEMS:
        pd.testing.assert_frame_equal(frames[stem], again[stem])
    other = aq.build(None, 7, N)
    assert not frames["bronze_va_acq_orders"].equals(other["bronze_va_acq_orders"])


def test_does_not_write_files(tmp_path):
    aq.build(tmp_path, 42, 500)
    assert list(tmp_path.iterdir()) == []


def test_schema_and_integrity(frames):
    o = frames["bronze_va_acq_orders"]
    v = frames["bronze_va_acq_vendors"]
    assert len(o) == N
    assert o["order_id"].is_unique
    assert len(v) == aq.VENDOR_COUNT
    assert v["vendor_id"].is_unique
    assert o["vendor_id"].isin(v["vendor_id"]).all()
    assert o["category"].isin(aq.CATEGORIES).all()
    assert o["contract_vehicle"].isin(aq.CONTRACT_VEHICLES).all()
    assert (o["quantity"] > 0).all()
    assert (o["order_amount"] >= 0).all()
    assert o["order_status"].isin(["Delivered", "Open", "Cancelled"]).all()
    starts = pd.to_datetime(o["order_date"])
    assert starts.min() >= pd.Timestamp(_dims.FY_START)
    assert starts.max() <= pd.Timestamp(_dims.FY_END)


def test_delivery_dates_only_for_delivered(frames):
    o = frames["bronze_va_acq_orders"]
    assert o.loc[o["order_status"] == "Delivered", "delivered_date"].notna().all()
    assert o.loc[o["order_status"] != "Delivered", "delivered_date"].isna().all()
    d = o[o["order_status"] == "Delivered"]
    assert pd.to_datetime(d["delivered_date"]).max() <= pd.Timestamp(_dims.FY_END)


def test_weak_vendors_are_late_more_often(frames, delivered):
    per = delivered.groupby("vendor_id")["late"].agg(["mean", "size"])
    per = per[per["size"] >= 20]
    assert per["mean"].max() > 0.35
    assert per["mean"].median() < 0.25


def test_medical_supply_disruption_mid_window(delivered):
    med = delivered[delivered["category"] == "Medical Supplies"].copy()
    med["m"] = pd.to_datetime(med["order_date"]).dt.to_period("M")
    months = sorted(med["m"].unique())
    mid = med[med["m"].isin(months[14:21])]["late"].mean()
    rest = med[~med["m"].isin(months[14:21])]["late"].mean()
    assert mid > rest + 0.1


def test_open_market_share_grows(frames):
    o = frames["bronze_va_acq_orders"]
    d = pd.to_datetime(o["order_date"])
    first = o[d < pd.Timestamp("2024-10-01")]
    last = o[d >= pd.Timestamp("2025-10-01")]
    share = lambda x: (x["contract_vehicle"] == "Open Market").mean()  # noqa: E731
    assert share(last) > share(first)
