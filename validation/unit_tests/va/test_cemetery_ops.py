"""Offline tests for the VA cemetery operations generator (NN 70)."""

from __future__ import annotations

import pandas as pd
import pytest

from generators.va import _dims
from generators.va import cemetery_ops as co


@pytest.fixture(scope="module")
def frames() -> dict[str, pd.DataFrame]:
    return co.build(None, 42, 4000)


def test_keys_and_stems(frames) -> None:
    assert co.KEY == "va_cemetery"
    assert set(frames) == set(co.STEMS)
    assert all(s.startswith("bronze_va_cemetery_") for s in co.STEMS)
    assert co.DEFAULT_COUNT <= 500_000


def test_deterministic_and_seed_sensitive() -> None:
    a, b = co.build(None, 7, 300), co.build(None, 7, 300)
    for stem in co.STEMS:
        pd.testing.assert_frame_equal(a[stem], b[stem])
    c = co.build(None, 8, 300)
    assert not a["bronze_va_cemetery_interments"].equals(
        c["bronze_va_cemetery_interments"]
    )


def test_cemeteries_are_invented_and_capacity_is_consistent(frames) -> None:
    cem = frames["bronze_va_cemetery_cemeteries"]
    assert len(cem) == co.CEMETERY_COUNT
    assert cem["cemetery_id"].is_unique and cem["cemetery_name"].is_unique
    assert cem["cemetery_name"].str.endswith(" National Cemetery").all()
    assert cem["state"].isin(_dims.STATES).all()
    assert cem["latitude"].between(*_dims.US_LAT_RANGE).all()
    assert cem["longitude"].between(*_dims.US_LON_RANGE).all()
    assert (cem["plots_remaining"] > 0).all()
    assert (cem["total_plots"] > cem["plots_remaining"]).all()
    ratio = cem["plots_remaining"] / cem["annual_interment_pace"]
    assert (ratio.round(1) - cem["years_to_closure"]).abs().max() < 0.06
    # story: a dozen cemeteries are within five years of closure
    assert (cem["years_to_closure"] < 5.5).sum() >= co.NEAR_CLOSURE_COUNT


def test_interments_rules(frames) -> None:
    ints = frames["bronze_va_cemetery_interments"]
    cem = frames["bronze_va_cemetery_cemeteries"]
    assert len(ints) == 4000 and ints["interment_id"].is_unique
    assert ints["cemetery_id"].isin(cem["cemetery_id"]).all()
    assert ints["interment_type"].isin(co.INTERMENT_TYPES).all()
    req = pd.to_datetime(ints["request_date"])
    dte = pd.to_datetime(ints["interment_date"])
    assert req.min() >= pd.Timestamp(_dims.FY_START)
    assert dte.max() <= pd.Timestamp(_dims.FY_END)
    assert ((dte - req).dt.days == ints["scheduling_lead_days"]).all()
    assert ints["scheduling_lead_days"].between(1, 45).all()


def test_busy_sites_schedule_slower(frames) -> None:
    ints = frames["bronze_va_cemetery_interments"]
    cem = frames["bronze_va_cemetery_cemeteries"]
    merged = ints.merge(cem[["cemetery_id", "is_busy_site"]], on="cemetery_id")
    means = merged.groupby("is_busy_site")["scheduling_lead_days"].mean()
    assert means[True] > means[False] + 2


def test_cremation_share_rises(frames) -> None:
    ints = frames["bronze_va_cemetery_interments"]
    year = pd.to_datetime(ints["request_date"]).dt.year
    early = ints[year <= 2024]["interment_type"].eq("Casketed").mean()
    late = ints[year >= 2026]["interment_type"].eq("Casketed").mean()
    assert late < early


def test_marker_orders_rules(frames) -> None:
    mk = frames["bronze_va_cemetery_marker_orders"]
    ints = frames["bronze_va_cemetery_interments"]
    assert mk["order_id"].is_unique
    assert mk["interment_id"].isin(ints["interment_id"]).all()
    assert set(mk["marker_type"]) <= set(co.MARKER_TYPES)
    assert set(mk["order_status"]) <= {"Set", "Pending"}
    done = mk[mk["order_status"] == "Set"]
    pend = mk[mk["order_status"] == "Pending"]
    assert done["days_to_set"].notna().all() and done["set_date"].notna().all()
    assert pend["days_to_set"].isna().all() and pend["set_date"].isna().all()
    assert (done["days_to_set"] >= 5).all()
    assert pd.to_datetime(done["set_date"]).max() <= pd.Timestamp(_dims.FY_END)
    pct60 = (done["days_to_set"] <= co.MARKER_TARGET_DAYS).mean()
    assert 0.5 < pct60 < 0.95
    niche = mk[mk["marker_type"] == "Niche Cover"].merge(
        ints[["interment_id", "interment_type"]], on="interment_id"
    )
    assert (niche["interment_type"] == "Columbarium").all()


def test_grounds_audits_scores(frames) -> None:
    au = frames["bronze_va_cemetery_grounds_audits"]
    cem = frames["bronze_va_cemetery_cemeteries"]
    assert len(au) == len(cem) * 12  # one audit per cemetery per fiscal quarter
    assert au["audit_id"].is_unique
    for col in ("height_alignment_score", "cleanliness_score"):
        assert au[col].between(0, 100).all()
    dates = pd.to_datetime(au["audit_date"])
    assert dates.min() >= pd.Timestamp(_dims.FY_START)
    assert dates.max() <= pd.Timestamp(_dims.FY_END)


def test_no_wallclock_dependence() -> None:
    import inspect

    src = inspect.getsource(co)
    assert "datetime.now" not in src and "date.today" not in src
