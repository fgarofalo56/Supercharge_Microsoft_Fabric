"""Unit tests for the SAP ERP generator (sap_erp dataset)."""

from __future__ import annotations

from datetime import datetime

import pandas as pd
import pytest

from data_generation.generators.dataset_builders import BUILDERS
from data_generation.generators.dataset_catalog import DATASET_STEMS, DEFAULT_COUNTS
from data_generation.generators.sap import (
    HIERARCHY_LEAVES,
    build_sap_erp,
    convert_amount,
    invert_date,
    rate_in_force,
    uninvert_date,
)

START = datetime(2024, 1, 1)
END = datetime(2025, 12, 31)
N = 1500

COLUMNS = {
    "bronze_sap_t001": ["BUKRS", "BUTXT", "WAERS", "LAND1"],
    "bronze_sap_tvko": ["VKORG", "VTEXT", "BUKRS"],
    "bronze_sap_mara": ["MATNR", "MAKTX", "MTART", "MATKL", "MEINS"],
    "bronze_sap_kna1": ["KUNNR", "NAME1", "LAND1", "ORT01", "KDGRP"],
    "bronze_sap_vbak": [
        "VBELN", "AUDAT", "VKORG", "VTWEG", "SPART", "KUNNR", "NETWR", "WAERK",
    ],
    "bronze_sap_vbap": ["VBELN", "POSNR", "MATNR", "KWMENG", "NETWR"],
    "bronze_sap_vbrk": ["VBELN", "FKART", "FKDAT", "VKORG", "KUNAG", "NETWR", "WAERK"],
    "bronze_sap_vbrp": ["VBELN", "POSNR", "MATNR", "FKIMG", "NETWR", "AUBEL", "AUPOS"],
    "bronze_sap_bkpf": ["BUKRS", "BELNR", "GJAHR", "BLART", "BUDAT", "WAERS"],
    "bronze_sap_bseg": [
        "BUKRS", "BELNR", "GJAHR", "BUZEI", "HKONT", "SHKZG", "DMBTR", "WRBTR",
    ],
    "bronze_sap_tcurr": ["KURST", "FCURR", "TCURR", "GDATU", "UKURS", "FFACT", "TFACT"],
    "bronze_sap_gl_hierarchy": ["node_id", "parent_node_id", "node_text", "level", "HKONT"],
}  # fmt: skip


@pytest.fixture(scope="module")
def frames() -> dict[str, pd.DataFrame]:
    return build_sap_erp(N, 7, START, END)


def _usd(row_amount: float, ccy: str, ymd: str, tcurr: pd.DataFrame) -> float:
    if ccy == "USD":
        return row_amount
    return convert_amount(row_amount, *rate_in_force(tcurr, ccy, ymd))


def test_registered_in_catalog_and_builders() -> None:
    assert list(COLUMNS) == DATASET_STEMS["sap_erp"]
    assert DEFAULT_COUNTS["sap_erp"] == 40_000
    assert "sap_erp" in BUILDERS


def test_twelve_frames_with_exact_columns(frames: dict[str, pd.DataFrame]) -> None:
    assert set(frames) == set(COLUMNS)
    for stem, cols in COLUMNS.items():
        assert list(frames[stem].columns) == cols, stem
        assert len(frames[stem]) > 0, stem


def test_seed_determinism() -> None:
    a = build_sap_erp(300, 11, START, END)
    b = build_sap_erp(300, 11, START, END)
    c = build_sap_erp(300, 12, START, END)
    for stem in COLUMNS:
        pd.testing.assert_frame_equal(a[stem], b[stem])
    assert not a["bronze_sap_vbak"].equals(c["bronze_sap_vbak"])


def test_org_company_currency_spread(frames: dict[str, pd.DataFrame]) -> None:
    t001, tvko = frames["bronze_sap_t001"], frames["bronze_sap_tvko"]
    assert set(t001["BUKRS"]) == {"1000", "2000", "3000", "4000"}
    assert set(t001["WAERS"]) == {"USD", "EUR", "GBP", "JPY"}
    assert set(tvko["BUKRS"]) == set(t001["BUKRS"])
    vbrk = frames["bronze_sap_vbrk"]
    assert vbrk["VKORG"].nunique() >= 3
    assert vbrk["WAERK"].nunique() >= 3
    # billing currency equals the company-code currency of the sales org
    ccy = tvko.merge(t001, on="BUKRS").set_index("VKORG")["WAERS"]
    assert (vbrk["VKORG"].map(ccy) == vbrk["WAERK"]).all()


def test_history_spans_24_months(frames: dict[str, pd.DataFrame]) -> None:
    billing = pd.to_datetime(frames["bronze_sap_vbrk"]["FKDAT"], format="%Y%m%d")
    gl = pd.to_datetime(frames["bronze_sap_bkpf"]["BUDAT"], format="%Y%m%d")
    for series in (billing, gl):
        assert series.dt.to_period("M").nunique() >= 24


def test_material_groups_and_usd_share(frames: dict[str, pd.DataFrame]) -> None:
    mara = frames["bronze_sap_mara"]
    assert mara["MATKL"].nunique() >= 6
    assert all(len(m) == 18 for m in mara["MATNR"])
    vbrp = frames["bronze_sap_vbrp"].merge(mara, on="MATNR")
    vbrk = frames["bronze_sap_vbrk"][["VBELN", "FKDAT", "WAERK"]]
    vbrp = vbrp.merge(vbrk, on="VBELN")
    tcurr = frames["bronze_sap_tcurr"]
    vbrp["usd"] = [
        _usd(a, c, d, tcurr)
        for a, c, d in zip(vbrp["NETWR"], vbrp["WAERK"], vbrp["FKDAT"], strict=True)
    ]
    share = vbrp.groupby("MATKL")["usd"].sum() / vbrp["usd"].sum()
    assert share.max() <= 0.40
    assert share.min() > 0.0


def test_gdatu_inversion_round_trip(frames: dict[str, pd.DataFrame]) -> None:
    assert invert_date("20240101") == "79759898"
    for g in frames["bronze_sap_tcurr"]["GDATU"]:
        assert len(g) == 8
        assert invert_date(uninvert_date(g)) == g
    assert uninvert_date("79759898") == "20240101"


def test_tcurr_covers_history_with_real_movement(
    frames: dict[str, pd.DataFrame],
) -> None:
    t = frames["bronze_sap_tcurr"]
    assert set(t["KURST"]) == {"M"} and set(t["TCURR"]) == {"USD"}
    assert set(t["FCURR"]) == {"EUR", "GBP", "JPY"}
    eur = t[t["FCURR"] == "EUR"]
    valid = sorted(eur["GDATU"].map(uninvert_date))
    assert valid[0] == "20231201" and valid[-1] == "20251201"
    assert len(valid) == 25
    assert eur["UKURS"].nunique() > 20
    assert (t[t["FCURR"] == "EUR"]["UKURS"] > 0).all()
    assert (t[t["FCURR"] == "GBP"]["UKURS"] < 0).all()
    assert (t[t["FCURR"] == "JPY"]["FFACT"] == 100).all()


def test_convert_amount_direct_indirect_factor() -> None:
    # direct: 1000 EUR at 1.10 USD per EUR
    assert convert_amount(1000, 1.10, 1, 1) == pytest.approx(1100.0)
    # indirect: 0.80 GBP per USD -> 800 GBP = 1000 USD
    assert convert_amount(800, -0.80, 1, 1) == pytest.approx(1000.0)
    # factor: 0.65 USD per 100 JPY -> 100000 JPY = 650 USD
    assert convert_amount(100000, 0.65, 100, 1) == pytest.approx(650.0)


def test_rate_in_force_picks_latest_valid_from(frames: dict[str, pd.DataFrame]) -> None:
    t = frames["bronze_sap_tcurr"]
    mid = t[(t["FCURR"] == "EUR") & (t["GDATU"] == invert_date("20240301"))]
    assert rate_in_force(t, "EUR", "20240315")[0] == float(mid["UKURS"].iloc[0])
    assert rate_in_force(t, "EUR", "20240301")[0] == float(mid["UKURS"].iloc[0])
    with pytest.raises(ValueError):
        rate_in_force(t, "EUR", "20230101")


def test_sales_integrity(frames: dict[str, pd.DataFrame]) -> None:
    vbak, vbap = frames["bronze_sap_vbak"], frames["bronze_sap_vbap"]
    vbrk, vbrp = frames["bronze_sap_vbrk"], frames["bronze_sap_vbrp"]
    order_items = set(zip(vbap["VBELN"], vbap["POSNR"], strict=True))
    assert set(zip(vbrp["AUBEL"], vbrp["AUPOS"], strict=True)) <= order_items
    for head, item in ((vbak, vbap), (vbrk, vbrp)):
        sums = item.groupby("VBELN")["NETWR"].sum().round(2)
        merged = head.set_index("VBELN")["NETWR"].round(2)
        assert (merged == sums.reindex(merged.index)).all()
    # last weeks are partly unbilled, so order intake differs from billing
    assert len(vbrk) < len(vbak)
    assert vbrp["AUBEL"].nunique() == len(vbrk)
    assert (
        vbrk["FKDAT"]
        >= vbrk["VBELN"]
        .map(vbrp.set_index("VBELN")["AUBEL"].to_dict())
        .map(vbak.set_index("VBELN")["AUDAT"])
    ).all()


def test_every_document_balances(frames: dict[str, pd.DataFrame]) -> None:
    bseg = frames["bronze_sap_bseg"].copy()
    assert (bseg["DMBTR"] > 0).all()
    assert (bseg["DMBTR"] == bseg["WRBTR"]).all()
    bseg["cents"] = (bseg["DMBTR"] * 100).round().astype("int64")
    bseg["signed"] = bseg["cents"].where(bseg["SHKZG"] == "S", -bseg["cents"])
    balance = bseg.groupby(["BUKRS", "BELNR", "GJAHR"])["signed"].sum()
    assert (balance == 0).all()
    keys = frames["bronze_sap_bkpf"][["BUKRS", "BELNR", "GJAHR"]]
    assert len(keys) == len(keys.drop_duplicates())
    assert set(map(tuple, keys.to_numpy())) == set(balance.index)


def test_gross_margin_is_believable(frames: dict[str, pd.DataFrame]) -> None:
    bseg = frames["bronze_sap_bseg"]
    for bukrs, g in bseg.groupby("BUKRS"):
        rev = g.loc[g["HKONT"].isin(["0000800000", "0000810000"]), "DMBTR"].sum()
        cogs = g.loc[g["HKONT"] == "0000500000", "DMBTR"].sum()
        opex = g.loc[
            g["HKONT"].isin(["0000620000", "0000640000", "0000660000"]), "DMBTR"
        ].sum()
        assert 0.30 <= 1 - cogs / rev <= 0.45, bukrs
        assert 0.05 <= (rev - cogs - opex) / rev <= 0.30, bukrs


def test_hierarchy_shape_and_leaf_coverage(frames: dict[str, pd.DataFrame]) -> None:
    h = frames["bronze_sap_gl_hierarchy"]
    assert sorted(h["level"].unique()) == [1, 2, 3]
    ids = set(h["node_id"])
    assert len(ids) == len(h)
    parents = set(h["parent_node_id"].dropna())
    assert parents <= ids
    assert h.loc[h["level"] == 1, "parent_node_id"].isna().all()
    assert {"PL", "BS", "GM", "OPEX", "REV", "COGS", "PERS", "SELL", "ADMIN"} <= ids
    leaves = h[~h["node_id"].isin(parents)]
    assert leaves["HKONT"].notna().all()
    assert h.loc[h["node_id"].isin(parents), "HKONT"].isna().all()
    assert all(len(a) == 10 for a in leaves["HKONT"])
    assert leaves["HKONT"].is_unique
    assert set(frames["bronze_sap_bseg"]["HKONT"]) <= set(leaves["HKONT"])
    assert set(HIERARCHY_LEAVES.values()) == set(leaves["HKONT"])
