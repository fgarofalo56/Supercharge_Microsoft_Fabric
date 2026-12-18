"""SAP calculation-view logic: currency conversion and the GL P&L roll-up.

The notebooks keep their transformation logic in cells marked ``# PURE-LOGIC``
(pandas only). These tests run exactly those cells, with no Spark, so the code that
ships in the notebook is the code under test.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import pytest

from data_generation.generators.sap import (
    SapErpGenerator,
    convert_amount,
    rate_in_force,
)

ROOT = Path(__file__).resolve().parents[3]
SEPARATOR = "# COMMAND ----------"
MARKER = "# PURE-LOGIC"


def _load_pure(rel_path: str) -> dict[str, Any]:
    text = (ROOT / rel_path).read_text(encoding="utf-8")
    ns: dict[str, Any] = {"__name__": rel_path}
    for cell in text.split(SEPARATOR):
        lines = [ln for ln in cell.strip().splitlines() if ln.strip()]
        if lines and lines[0].strip() == MARKER:
            exec(compile(cell, rel_path, "exec"), ns)
    return ns


@pytest.fixture(scope="module")
def silver() -> dict[str, Any]:
    return _load_pure("notebooks/silver/91_sap_erp_conformed.py")


@pytest.fixture(scope="module")
def gold() -> dict[str, Any]:
    return _load_pure("notebooks/gold/91_sap_calc_views.py")


# --------------------------------------------------------------------------
# Hand-computed fixture: one rate change on 2024-02-01, three quotation styles
# --------------------------------------------------------------------------


def _tcurr_fixture(silver: dict[str, Any]) -> pd.DataFrame:
    def row(fcurr: str, ymd: str, ukurs: float, ffact: float) -> dict[str, Any]:
        return {
            "KURST": "M",
            "FCURR": fcurr,
            "TCURR": "USD",
            "GDATU": str(99999999 - int(ymd)),
            "UKURS": ukurs,
            "FFACT": ffact,
            "TFACT": 1.0,
        }

    return pd.DataFrame(
        [
            # EUR direct: 1 EUR = 1.10 USD, then 1.20
            row("EUR", "20240101", 1.10, 1.0),
            row("EUR", "20240201", 1.20, 1.0),
            # GBP indirect: 0.80 GBP per USD (1 GBP = 1.25 USD), then 0.50 (1 GBP = 2.00 USD)
            row("GBP", "20240101", -0.80, 1.0),
            row("GBP", "20240201", -0.50, 1.0),
            # JPY quoted per 100: 0.65 USD per 100 JPY, then 0.70
            row("JPY", "20240101", 0.65, 100.0),
            row("JPY", "20240201", 0.70, 100.0),
        ]
    )


@pytest.fixture(scope="module")
def fx(silver: dict[str, Any]) -> pd.DataFrame:
    return silver["build_fx_rate"](_tcurr_fixture(silver))


def test_gdatu_uninversion(silver: dict[str, Any]) -> None:
    assert silver["uninvert_gdatu"]("79759798") == "20240201"
    assert silver["uninvert_gdatu"](str(99999999 - 20241231)) == "20241231"


def test_fx_rate_resolves_quotation_styles_and_valid_to(fx: pd.DataFrame) -> None:
    by = fx.set_index(["from_currency", fx["valid_from"].dt.strftime("%Y%m%d")])
    assert by.loc[("EUR", "20240101"), "rate_to_target"] == pytest.approx(1.10)
    assert by.loc[("GBP", "20240101"), "rate_to_target"] == pytest.approx(1 / 0.80)
    assert by.loc[("GBP", "20240201"), "rate_to_target"] == pytest.approx(2.0)
    assert by.loc[("JPY", "20240101"), "rate_to_target"] == pytest.approx(0.0065)
    # valid_to is the day before the next valid_from; the newest rate has no end
    assert by.loc[("EUR", "20240101"), "valid_to"] == pd.Timestamp("2024-01-31")
    assert pd.isna(by.loc[("EUR", "20240201"), "valid_to"])


def _billing(rows: list[tuple[str, str, float, float, str]]) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "billing_document": doc,
                "billing_date": pd.Timestamp(d).date(),
                "sales_org": "x",
                "company_code": "c",
                "material_group": "ZPUMPS",
                "customer_country": "XX",
                "document_currency": ccy,
                "billed_quantity": qty,
                "net_value": net,
            }
            for doc, d, net, qty, ccy in rows
        ]
    )


def _orders(rows: list[tuple[str, float, str]]) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "order_date": pd.Timestamp(d).date(),
                "sales_org": "x",
                "company_code": "c",
                "material_group": "ZPUMPS",
                "customer_country": "XX",
                "document_currency": ccy,
                "net_value": net,
            }
            for d, net, ccy in rows
        ]
    )


def test_conversion_at_rate_in_force_on_each_date(
    gold: dict[str, Any], fx: pd.DataFrame
) -> None:
    dates = [
        "2024-01-15",
        "2024-02-15",
        "2024-01-31",
        "2024-02-01",
        "2024-01-20",
        "2024-02-29",
    ]
    ccys = ["EUR", "EUR", "GBP", "GBP", "JPY", "JPY"]
    rate = gold["conversion_rate"](fx, ccys, pd.to_datetime(dates), "USD", "M")
    # hand computed: 1.10, 1.20, 1/0.80 = 1.25, 1/0.50 = 2.0 (valid from the 1st itself),
    # 0.65/100 = 0.0065, 0.70/100 = 0.007
    assert list(rate) == pytest.approx([1.10, 1.20, 1.25, 2.0, 0.0065, 0.007])
    assert gold["conversion_rate"](fx, ["USD"], pd.to_datetime(["2024-01-05"]), "USD")[
        0
    ] == pytest.approx(1.0)


def test_conversion_to_another_target_goes_through_the_pivot(
    gold: dict[str, Any], fx: pd.DataFrame
) -> None:
    # 1 USD in Feb = 1/1.20 EUR; 1 GBP in Feb = 2.00 USD = 2.00/1.20 EUR
    rate = gold["conversion_rate"](
        fx, ["USD", "GBP"], pd.to_datetime(["2024-02-10", "2024-02-10"]), "EUR", "M"
    )
    assert list(rate) == pytest.approx([1 / 1.20, 2.0 / 1.20])


def test_missing_rate_raises(gold: dict[str, Any], fx: pd.DataFrame) -> None:
    with pytest.raises(ValueError, match="no M rate"):
        gold["conversion_rate"](fx, ["EUR"], pd.to_datetime(["2023-12-31"]), "USD", "M")


def test_sales_revenue_across_a_rate_change(
    gold: dict[str, Any], fx: pd.DataFrame
) -> None:
    billing = _billing(
        [
            ("B1", "2024-01-15", 1000.0, 1, "EUR"),
            ("B2", "2024-02-15", 1000.0, 2, "EUR"),
            ("B3", "2024-02-01", 400.0, 3, "GBP"),
            ("B4", "2024-02-29", 100000.0, 4, "JPY"),
        ]
    )
    orders = _orders([("2024-01-10", 500.0, "EUR"), ("2024-02-20", 500.0, "EUR")])
    out = gold["build_sales_revenue"](billing, orders, fx, "USD", "M")
    out = out.set_index(["month", "document_currency"])
    jan, feb = pd.Timestamp("2024-01-01"), pd.Timestamp("2024-02-01")

    assert out.loc[(jan, "EUR"), "billed_net_target"] == pytest.approx(1100.0)
    assert out.loc[(jan, "EUR"), "ordered_net_target"] == pytest.approx(550.0)
    assert out.loc[(feb, "EUR"), "billed_net_target"] == pytest.approx(1200.0)
    assert out.loc[(feb, "EUR"), "ordered_net_target"] == pytest.approx(600.0)
    assert out.loc[(feb, "GBP"), "billed_net_target"] == pytest.approx(800.0)
    assert out.loc[(feb, "JPY"), "billed_net_target"] == pytest.approx(700.0)
    assert out.loc[(feb, "EUR"), "billed_net_doc"] == pytest.approx(1000.0)
    assert out.loc[(feb, "EUR"), "billing_documents"] == 1
    # constant currency: every item at the January rate
    assert out.loc[(feb, "EUR"), "billed_net_target_constant"] == pytest.approx(1100.0)
    assert out.loc[(feb, "GBP"), "billed_net_target_constant"] == pytest.approx(500.0)
    assert out.loc[(feb, "JPY"), "billed_net_target_constant"] == pytest.approx(650.0)
    effect = out["billed_net_target"] - out["billed_net_target_constant"]
    assert effect.sum() == pytest.approx(
        100.0 + 300.0 + 50.0
    )  # EUR + GBP + JPY in February
    # billing and ordering share one grain: no duplicate keys
    assert not out.index.duplicated().any()


def test_ordered_only_rows_have_zero_billing(
    gold: dict[str, Any], fx: pd.DataFrame
) -> None:
    billing = _billing([("B1", "2024-01-15", 1000.0, 1, "EUR")])
    orders = _orders([("2024-02-20", 500.0, "GBP")])
    out = gold["build_sales_revenue"](billing, orders, fx, "USD", "M")
    row = out[out["document_currency"] == "GBP"].iloc[0]
    assert row["ordered_net_target"] == pytest.approx(1000.0)  # 500 * 2.00
    assert row["billed_net_target"] == 0 and row["billing_documents"] == 0


# --------------------------------------------------------------------------
# Generated SAP data: conversion and the P&L roll-up against independent sums
# --------------------------------------------------------------------------


@pytest.fixture(scope="module")
def frames(monkeypatch_module: pytest.MonkeyPatch) -> dict[str, pd.DataFrame]:
    monkeypatch_module.setenv("FABRIC_POC_HASH_SALT", "test-salt")
    gen = SapErpGenerator(
        num_items=900,
        seed=11,
        start_date=datetime(2024, 1, 1),
        end_date=datetime(2025, 12, 31),
    )
    return gen.build()


@pytest.fixture(scope="module")
def monkeypatch_module():
    mp = pytest.MonkeyPatch()
    yield mp
    mp.undo()


@pytest.fixture(scope="module")
def gl_line(frames: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """What silver_sap_gl_line holds, built with pandas from the bronze frames."""
    bkpf, bseg = frames["bronze_sap_bkpf"], frames["bronze_sap_bseg"]
    gl = bseg.merge(bkpf, on=["BUKRS", "BELNR", "GJAHR"], how="inner")
    return pd.DataFrame(
        {
            "company_code": gl["BUKRS"],
            "document_number": gl["BELNR"],
            "fiscal_year": gl["GJAHR"],
            "posting_date": pd.to_datetime(gl["BUDAT"], format="%Y%m%d"),
            "local_currency": gl["WAERS"],
            "gl_account": gl["HKONT"],
            "signed_amount_local": np.where(
                gl["SHKZG"] == "S", gl["DMBTR"], -gl["DMBTR"]
            ),
        }
    )


def test_every_document_balances_to_zero(gl_line: pd.DataFrame) -> None:
    net = gl_line.groupby(["company_code", "document_number", "fiscal_year"])[
        "signed_amount_local"
    ].sum()
    assert net.abs().max() < 0.015
    assert len(net) > 100


def _descendant_accounts(h: pd.DataFrame, node: str) -> set[str]:
    children: dict[str, list[str]] = {}
    for r in h.itertuples():
        if isinstance(r.parent_node_id, str):
            children.setdefault(r.parent_node_id, []).append(r.node_id)
    acc = {r.node_id: r.HKONT for r in h.itertuples() if isinstance(r.HKONT, str)}
    out: set[str] = set()
    stack = [node]
    while stack:
        n = stack.pop()
        if n in acc:
            out.add(acc[n])
        stack.extend(children.get(n, []))
    return out


def test_pnl_rolls_up_to_bseg_at_every_level(
    gold: dict[str, Any],
    silver: dict[str, Any],
    frames: dict[str, pd.DataFrame],
    gl_line: pd.DataFrame,
) -> None:
    h = frames["bronze_sap_gl_hierarchy"]
    fx = silver["build_fx_rate"](frames["bronze_sap_tcurr"])
    flat = silver["flatten_hierarchy"](h)
    pnl = gold["build_gl_pnl"](gl_line, flat, fx, "USD", "M", "PL")

    assert set(pnl["level1_node"]) == {
        "PL"
    }  # balance sheet accounts are not in the P&L
    month_of = gl_line["posting_date"].dt.to_period("M").dt.to_timestamp()
    checked = 0
    for level in ("level1_node", "level2_node", "level3_node"):
        for node, got in (
            pnl.groupby(["company_code", "month", level])["amount_local"].sum().items()
        ):
            company, month, node_id = node
            accounts = _descendant_accounts(h, node_id)
            mask = (
                (gl_line["company_code"] == company)
                & (month_of == month)
                & gl_line["gl_account"].isin(accounts)
            )
            expected = -gl_line.loc[mask, "signed_amount_local"].sum()
            assert got == pytest.approx(expected, abs=0.02), (level, node)
            checked += 1
    assert checked > 100

    # reporting sign: revenue positive, cost of sales negative, operating profit positive
    by_leaf = pnl.groupby("level3_node")["amount_local"].sum()
    assert by_leaf["REV"] > 0 and by_leaf["COGS"] < 0 and by_leaf["PERS"] < 0
    assert pnl["amount_local"].sum() > 0


def test_pnl_target_amounts_match_independent_conversion(
    gold: dict[str, Any],
    silver: dict[str, Any],
    frames: dict[str, pd.DataFrame],
    gl_line: pd.DataFrame,
) -> None:
    tcurr = frames["bronze_sap_tcurr"]
    fx = silver["build_fx_rate"](tcurr)
    flat = silver["flatten_hierarchy"](frames["bronze_sap_gl_hierarchy"])
    pnl = gold["build_gl_pnl"](gl_line, flat, fx, "USD", "M", "PL")
    pl_accounts = set(flat.loc[flat["level1_node"] == "PL", "gl_account"])
    lines = gl_line[gl_line["gl_account"].isin(pl_accounts)]
    expected = 0.0
    for r in lines.itertuples():
        amount = -r.signed_amount_local
        if r.local_currency == "USD":
            expected += amount
        else:
            ukurs, ffact, tfact = rate_in_force(
                tcurr, r.local_currency, r.posting_date.strftime("%Y%m%d")
            )
            expected += convert_amount(amount, ukurs, ffact, tfact)
    assert pnl["amount_target"].sum() == pytest.approx(expected, rel=1e-6, abs=1.0)
    # indirect (GBP) and factor (JPY) quotes are part of the check
    assert {"GBP", "JPY"} <= set(pnl["local_currency"])


def test_sales_revenue_matches_independent_conversion(
    gold: dict[str, Any], silver: dict[str, Any], frames: dict[str, pd.DataFrame]
) -> None:
    tcurr = frames["bronze_sap_tcurr"]
    fx = silver["build_fx_rate"](tcurr)
    vbrk, vbrp = frames["bronze_sap_vbrk"], frames["bronze_sap_vbrp"]
    mara, kna1 = frames["bronze_sap_mara"], frames["bronze_sap_kna1"]
    tvko = frames["bronze_sap_tvko"]
    b = (
        vbrp.merge(vbrk, on="VBELN", suffixes=("", "_h"))
        .merge(tvko[["VKORG", "BUKRS"]], on="VKORG")
        .merge(mara[["MATNR", "MATKL"]], on="MATNR")
        .merge(kna1[["KUNNR", "LAND1"]], left_on="KUNAG", right_on="KUNNR")
    )
    billing = pd.DataFrame(
        {
            "billing_document": b["VBELN"],
            "billing_date": pd.to_datetime(b["FKDAT"], format="%Y%m%d"),
            "sales_org": b["VKORG"],
            "company_code": b["BUKRS"],
            "material_group": b["MATKL"],
            "customer_country": b["LAND1"],
            "document_currency": b["WAERK"],
            "billed_quantity": b["FKIMG"],
            "net_value": b["NETWR"],
        }
    )
    a = (
        frames["bronze_sap_vbap"]
        .merge(frames["bronze_sap_vbak"], on="VBELN", suffixes=("", "_h"))
        .merge(tvko[["VKORG", "BUKRS"]], on="VKORG")
        .merge(mara[["MATNR", "MATKL"]], on="MATNR")
        .merge(kna1[["KUNNR", "LAND1"]], on="KUNNR")
    )
    orders = pd.DataFrame(
        {
            "order_date": pd.to_datetime(a["AUDAT"], format="%Y%m%d"),
            "sales_org": a["VKORG"],
            "company_code": a["BUKRS"],
            "material_group": a["MATKL"],
            "customer_country": a["LAND1"],
            "document_currency": a["WAERK"],
            "net_value": a["NETWR"],
        }
    )
    out = gold["build_sales_revenue"](billing, orders, fx, "USD", "M")

    def to_usd(df: pd.DataFrame, date_col: str) -> float:
        total = 0.0
        for r in df.itertuples():
            ccy = r.document_currency
            if ccy == "USD":
                total += r.net_value
                continue
            ukurs, ffact, tfact = rate_in_force(
                tcurr, ccy, getattr(r, date_col).strftime("%Y%m%d")
            )
            total += convert_amount(r.net_value, ukurs, ffact, tfact)
        return total

    assert out["billed_net_target"].sum() == pytest.approx(
        to_usd(billing, "billing_date"), rel=1e-6
    )
    assert out["ordered_net_target"].sum() == pytest.approx(
        to_usd(orders, "order_date"), rel=1e-6
    )
    assert out["billed_net_doc"].sum() == pytest.approx(
        billing["net_value"].sum(), rel=1e-9
    )
    assert out["billing_documents"].sum() >= billing["billing_document"].nunique()
