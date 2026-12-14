"""Tests for the synthetic public health reporting generator and its gold suppression.

The suppression function is loaded from the gold notebook source, so the code
under test is the code that ships. No Spark, no network.
"""

from __future__ import annotations

import ast
import os
import re
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import pytest
import yaml

from generators.va import public_health_reporting as mod

REPO_ROOT = Path(__file__).resolve().parents[3]
GOLD_NB = REPO_ROOT / "notebooks" / "gold" / "90_public_health_program_summary.py"
SILVER_NB = REPO_ROOT / "notebooks" / "silver" / "90_public_health_person_cleansed.py"
BRONZE_NB = REPO_ROOT / "notebooks" / "bronze" / "90_public_health_person.py"
MANIFESTS = REPO_ROOT / "scripts" / "demo_deploy" / "usecases"
GOVERNED = MANIFESTS / "public-health-safe-sharing.yaml"
OVERWIDE = MANIFESTS / "public-health-overwide-antipattern.yaml"
DOC = REPO_ROOT / "docs" / "use-cases" / "governance" / "public-health-safe-sharing.md"
STEM = "bronze_public_health_person"
THRESHOLD = 11


@pytest.fixture(scope="module", autouse=True)
def _salt():
    with pytest.MonkeyPatch.context() as mp:
        mp.setenv("FABRIC_POC_HASH_SALT", "unit-test-throwaway-salt")
        yield


@pytest.fixture(scope="module")
def frame() -> pd.DataFrame:
    return mod.build(None, 42, None)[STEM]


# --------------------------------------------------------------- notebook loader


def _load_notebook() -> dict[str, Any]:
    """Exec the notebook's pure constants and functions (never the Spark cells)."""
    tree = ast.parse(GOLD_NB.read_text(encoding="utf-8"))
    names = {
        "SMALL_CELL_THRESHOLD",
        "DIMENSIONS",
        "DERIVED_COLUMNS",
        "REGIONS",
        "PROGRAMS",
        "CONDITION_GROUPS",
        "PUBLISHED_TOTALS_BY",
        "GOLD_COLUMNS",
    }
    funcs = {"_groups", "_determined", "suppress_small_cells"}
    body = [
        n
        for n in tree.body
        if (isinstance(n, ast.FunctionDef) and n.name in funcs)
        or (
            isinstance(n, ast.Assign)
            and any(getattr(t, "id", "") in names for t in n.targets)
        )
    ]
    ns: dict[str, Any] = {}
    exec(compile(ast.Module(body=body, type_ignores=[]), str(GOLD_NB), "exec"), ns)
    assert funcs <= set(ns), "suppression functions not found in the gold notebook"
    return ns


NB = _load_notebook()
suppress = NB["suppress_small_cells"]


def _cells(frame: pd.DataFrame) -> list[dict[str, Any]]:
    grouped = frame.groupby(["region", "program", "diagnosis_group"]).agg(
        n=("person_id", "count"), avg=("months_enrolled", "mean")
    )
    cells = []
    for r in NB["REGIONS"]:
        for p in NB["PROGRAMS"]:
            for c in NB["CONDITION_GROUPS"]:
                if (r, p, c) in grouped.index:
                    n, avg = grouped.loc[(r, p, c)]
                    n, avg = int(n), round(float(avg), 1)
                else:
                    n, avg = 0, None
                cells.append(
                    {
                        "region": r,
                        "program": p,
                        "condition_group": c,
                        "true_count": n,
                        "avg_months_enrolled": avg,
                    }
                )
    return cells


# ------------------------------------------------------------------- generator


def test_registry_contract():
    assert mod.KEY == "public_health_reporting"
    assert mod.STEMS == [STEM]
    assert 0 < mod.DEFAULT_COUNT <= 500_000
    assert mod.REQUIRES_ENV == ("FABRIC_POC_HASH_SALT",)


def test_registered_with_salt_requirement():
    from generators.va import VA_REQUIRES_ENV, VA_STEMS

    assert VA_STEMS["public_health_reporting"] == [STEM]
    assert VA_REQUIRES_ENV["public_health_reporting"] == ("FABRIC_POC_HASH_SALT",)


def test_deterministic_and_writes_nothing(tmp_path, frame):
    again = mod.build(tmp_path, 42, None)[STEM]
    pd.testing.assert_frame_equal(frame, again)
    assert list(tmp_path.iterdir()) == []
    assert not frame.equals(mod.build(None, 7, None)[STEM])


def test_schema_and_keys(frame):
    assert list(frame.columns) == mod.PERSON_COLUMNS
    assert frame["person_id"].is_unique
    assert frame["person_id"].str.fullmatch(r"PH\d{6}").all()
    assert len(frame) == mod.DEFAULT_COUNT


def test_count_cap_and_floor():
    assert len(mod.build(None, 1, 10)[STEM]) == 10
    assert len(mod.build(None, 1, 0)[STEM]) == 1
    assert mod.MAX_COUNT == 500_000


def test_salt_is_required(monkeypatch):
    monkeypatch.delenv("FABRIC_POC_HASH_SALT", raising=False)
    with pytest.raises(ValueError, match="FABRIC_POC_HASH_SALT"):
        mod.build(None, 1, 5)


def test_hash_depends_on_salt(monkeypatch, frame):
    monkeypatch.setenv("FABRIC_POC_HASH_SALT", "a-different-salt")
    other = mod.build(None, 42, 50)[STEM]
    assert not (
        other["record_hash"].to_numpy() == frame["record_hash"][:50].to_numpy()
    ).any()
    assert frame["record_hash"].str.fullmatch(r"[0-9a-f]{64}").all()


# ----------------------------------------------------------- impossible identifiers


def test_ssns_are_900_series_with_unissued_middle_group(frame):
    parts = frame["ssn"].str.extract(r"^(\d{3})-(\d{2})-(\d{4})$").astype(float)
    assert parts.notna().all().all(), "malformed SSN"
    assert parts[0].between(900, 999).all()
    assert parts[1].between(10, 49).all()
    assert parts[2].between(1, 9999).all()
    assert frame["ssn"].is_unique


def test_ssn_helper_never_uses_taxpayer_group_range():
    groups = {
        int(mod.synthetic_ssn(i, 12345).split("-")[1]) for i in range(0, 40_000, 7)
    }
    assert groups and min(groups) >= 10 and max(groups) <= 49


def test_card_numbers_are_published_test_numbers_that_pass_luhn(frame):
    assert set(mod.TEST_CARDS) == {
        "4111111111111111",
        "5555555555554444",
        "378282246310005",
        "6011111111111117",
    }
    for number in mod.TEST_CARDS:
        assert mod.luhn_valid(number), number
    assert set(frame["payment_card_number"]) <= set(mod.TEST_CARDS)
    assert (
        frame["card_type"] == frame["payment_card_number"].map(mod.TEST_CARDS)
    ).all()
    assert frame["card_expiry"].str.fullmatch(r"\d{2}/\d{2}").all()


def test_luhn_rejects_a_bad_number():
    assert not mod.luhn_valid("4111111111111112")


def test_email_and_names_are_fictional(frame):
    assert frame["email"].str.endswith("@example.com").all()
    assert set(frame["first_name"]) <= set(mod.FIRST_NAMES)
    assert set(frame["last_name"]) <= set(mod.LAST_NAMES)
    assert frame["birth_date"].between("1940-01-01", "2005-12-31").all()


def test_regions_are_fictional(frame):
    assert set(frame["region"]) <= set(mod.REGIONS)
    assert all(re.fullmatch(r"Region \d{2}", r) for r in mod.REGIONS)


def test_no_faker_and_no_clock():
    src = (
        REPO_ROOT / "data_generation/generators/va/public_health_reporting.py"
    ).read_text(encoding="utf-8")
    assert "faker" not in src.lower()
    assert "now()" not in src and "today()" not in src


# --------------------------------------------------------------- neutral naming


_FORBIDDEN = re.compile(r"(?i:veteran)|\bVA\b")


def _own_files() -> list[Path]:
    files = [GOLD_NB, SILVER_NB, BRONZE_NB, GOVERNED, OVERWIDE, DOC]
    files.append(REPO_ROOT / "data_generation/generators/va/public_health_reporting.py")
    return files


@pytest.mark.parametrize("path", _own_files(), ids=lambda p: p.name)
def test_no_va_or_veteran_wording(path):
    text = path.read_text(encoding="utf-8")
    # the generator lives in the "va" package (lowercase, a path), which is allowed
    assert not _FORBIDDEN.search(text), path.name


def test_no_va_wording_in_data(frame):
    blob = " ".join(frame.astype(str).to_numpy().ravel().tolist()[:5000])
    assert not _FORBIDDEN.search(blob)


# ---------------------------------------------------------------- small cells


def test_both_small_and_large_cells_exist_for_the_fixed_seed(frame):
    counts = [c["true_count"] for c in _cells(frame)]
    assert any(n < THRESHOLD for n in counts), "no small cell: the demo needs some"
    assert any(n >= THRESHOLD for n in counts), "every cell is small"


def test_threshold_constant_matches_policy():
    assert NB["SMALL_CELL_THRESHOLD"] == THRESHOLD
    assert list(NB["REGIONS"]) == mod.REGIONS
    assert list(NB["PROGRAMS"]) == mod.PROGRAMS
    assert list(NB["CONDITION_GROUPS"]) == mod.CONDITION_GROUPS
    assert tuple(NB["PUBLISHED_TOTALS_BY"]) == ()


def test_small_cells_suppressed(frame):
    rows, withheld = suppress(_cells(frame), THRESHOLD, NB["PUBLISHED_TOTALS_BY"])
    assert withheld == []
    suppressed = [r for r in rows if r["is_suppressed"]]
    visible = [r for r in rows if not r["is_suppressed"]]
    assert suppressed and visible
    # none below 11 remains, and a suppressed cell shows no number at all
    assert all(r["reported_count"] >= THRESHOLD for r in visible)
    assert all(r["reported_count"] is None for r in suppressed)
    assert all(r["avg_months_enrolled"] is None for r in suppressed)
    # every true small cell (zero included) was suppressed
    truth = {
        (c["region"], c["program"], c["condition_group"]): c for c in _cells(frame)
    }
    for r in rows:
        t = truth[(r["region"], r["program"], r["condition_group"])]
        if t["true_count"] < THRESHOLD:
            assert r["is_suppressed"]
        assert r["reported_count"] in (None, t["true_count"])


def test_zero_cells_are_suppressed():
    rows, _ = suppress(
        [{"region": "R", "program": "P", "condition_group": "C", "true_count": 0}],
        THRESHOLD,
    )
    assert rows[0]["is_suppressed"] and rows[0]["reported_count"] is None


def test_threshold_boundary():
    cells = [
        {"region": "R", "program": "P", "condition_group": str(n), "true_count": n}
        for n in (10, 11)
    ]
    rows, _ = suppress(cells, THRESHOLD)
    assert [r["is_suppressed"] for r in rows] == [True, False]


# ------------------------------------------------- attempts to recover a suppressed cell


def _attack(rows, cells, totals_by, withheld):
    """Return the suppressed cells an attacker can solve from what is published.

    The attacker sees the table (visible counts) and every published group total
    (the TRUE total of each group in ``totals_by`` that is not withheld). Cells are
    solved with linear algebra (unit vector in the row space) and the zero-sum case.
    """
    hidden = [i for i, r in enumerate(rows) if r["is_suppressed"]]
    col_of = {i: k for k, i in enumerate(hidden)}
    equations, solved = [], set()
    for grouping in totals_by:
        buckets: dict[tuple, list[int]] = {}
        for i, c in enumerate(cells):
            buckets.setdefault(tuple(c[d] for d in grouping), []).append(i)
        for key, idxs in buckets.items():
            if (tuple(grouping), key) in withheld:
                continue
            members = [i for i in idxs if rows[i]["is_suppressed"]]
            if not members:
                continue
            row = np.zeros(len(hidden))
            for i in members:
                row[col_of[i]] = 1.0
            equations.append(row)
            remainder = sum(cells[i]["true_count"] for i in members)
            if remainder == 0:
                solved.update(members)  # all hidden cells in the group must be 0
    if equations:
        a = np.vstack(equations)
        base = np.linalg.matrix_rank(a)
        for i in hidden:
            unit = np.zeros(len(hidden))
            unit[col_of[i]] = 1.0
            if np.linalg.matrix_rank(np.vstack([a, unit])) == base:
                solved.add(i)
    return solved


def _cell(region, program, cond, n):
    return {
        "region": region,
        "program": program,
        "condition_group": cond,
        "true_count": n,
        "avg_months_enrolled": 6.0,
    }


def test_attack_works_on_naive_suppression():
    """The check has teeth: primary-only suppression with a published total leaks."""
    cells = [
        _cell("R1", "P", "A", 5),
        _cell("R1", "P", "B", 20),
        _cell("R1", "P", "C", 30),
    ]
    naive = [{**c, "is_suppressed": c["true_count"] < THRESHOLD} for c in cells]
    assert _attack(naive, cells, [("region",)], []) == {0}


def test_complementary_suppression_blocks_subtraction():
    cells = [
        _cell("R1", "P", "A", 5), _cell("R1", "P", "B", 20), _cell("R1", "P", "C", 30),
        _cell("R2", "P", "A", 3), _cell("R2", "P", "B", 4), _cell("R2", "P", "C", 50),
        _cell("R3", "P", "A", 0), _cell("R3", "P", "B", 0), _cell("R3", "P", "C", 40),
        _cell("R4", "P", "A", 40), _cell("R4", "P", "B", 41), _cell("R4", "P", "C", 42),
    ]  # fmt: skip
    totals_by = [("region",)]
    rows, withheld = suppress(cells, THRESHOLD, totals_by)
    assert _attack(rows, cells, totals_by, withheld) == set()
    by_region = {}
    for r in rows:
        by_region.setdefault(r["region"], []).append(r["is_suppressed"])
    assert sum(by_region["R1"]) >= 2  # second cell hidden
    assert sum(by_region["R3"]) >= 2  # two zeros alone would reveal "both zero"
    assert not any(by_region["R4"])  # untouched group stays published
    assert all(r["reported_count"] is None for r in rows if r["is_suppressed"])


def test_overlapping_totals_cannot_be_solved(frame):
    cells = _cells(frame)
    totals_by = [("region",), ("program",), ("condition_group",)]
    rows, withheld = suppress(cells, THRESHOLD, totals_by)
    assert _attack(rows, cells, totals_by, withheld) == set()
    assert all(r["reported_count"] is None for r in rows if r["is_suppressed"])
    assert all(r["reported_count"] >= THRESHOLD for r in rows if not r["is_suppressed"])


def test_shipped_table_publishes_no_total_and_cannot_be_subtracted(frame):
    cells = _cells(frame)
    rows, withheld = suppress(cells, THRESHOLD, NB["PUBLISHED_TOTALS_BY"])
    assert _attack(rows, cells, NB["PUBLISHED_TOTALS_BY"], withheld) == set()
    # the only published sum is of visible cells, and it is NOT the true total
    true_total = sum(c["true_count"] for c in cells)
    visible_total = sum(r["reported_count"] for r in rows if not r["is_suppressed"])
    assert any(r["is_suppressed"] for r in rows)
    assert visible_total < true_total


def test_rates_and_complements_of_suppressed_cells_are_null():
    cells = [
        {**_cell("R1", "P", "A", 5), "rate": 0.4, "complement": 0.6},
        {**_cell("R1", "P", "B", 50), "rate": 0.5, "complement": 0.5},
    ]
    rows, _ = suppress(
        cells, THRESHOLD, derived=("avg_months_enrolled", "rate", "complement")
    )
    small, big = rows
    assert small["rate"] is None and small["complement"] is None
    assert small["avg_months_enrolled"] is None
    assert big["rate"] == 0.5 and big["complement"] == 0.5


def test_a_rate_cannot_reveal_a_suppressed_count(frame):
    """Recover each suppressed count from published rates: nothing is published to use."""
    cells = _cells(frame)
    for c in cells:
        c["rate"] = c["true_count"] / 100.0  # a rate whose denominator is public
    rows, _ = suppress(cells, THRESHOLD, derived=("avg_months_enrolled", "rate"))
    for r in rows:
        if r["is_suppressed"]:
            assert r["rate"] is None and r["reported_count"] is None


# ------------------------------------------------------------- gold columns, manifests


def test_gold_columns_declared_and_labelled():
    cols = NB["GOLD_COLUMNS"]
    assert set(cols) == {
        "gold_public_health_program_summary",
        "gold_public_health_person",
    }
    for table, names in cols.items():
        assert table.startswith("gold_public_health_")
        assert "data_label" in names
        assert len(names) == len(set(names))


def test_aggregate_table_has_no_person_columns():
    agg = NB["GOLD_COLUMNS"]["gold_public_health_program_summary"]
    banned = re.compile(r"person|ssn|name|birth|email|address|card|hash|diagnosis|id$")
    assert not [c for c in agg if banned.search(c)]


def test_person_columns_match_generator():
    person = NB["GOLD_COLUMNS"]["gold_public_health_person"]
    assert person[:-1] == mod.PERSON_COLUMNS


def _load(path: Path) -> dict[str, Any]:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def test_governed_manifest_has_only_aggregates():
    m = _load(GOVERNED)
    assert m["gold_tables"] == ["gold_public_health_program_summary"]
    gov = m["governance"]
    assert gov["public_shareable"] is True
    assert "gold_public_health_person" in gov["restricted_tables"]
    assert m["generators"][0]["key"] == "public_health_reporting"


def test_governed_report_does_not_call_partial_sums_complete():
    """Visuals that add up several cells must not claim that a number is complete."""
    cell = {"region", "program", "condition_group"}
    checked = 0
    for page in _load(GOVERNED)["report"]["pages"]:
        for visual in page["visuals"]:
            if visual["type"] != "matrix":
                continue
            fields = {f.split(".")[-1] for f in visual["rows"] + visual["columns"]}
            if cell <= fields:
                continue
            checked += 1
            title = visual["title"].lower()
            assert "blank means suppressed" not in title
            assert "published cells only" in title and "understates" in title
    assert checked


def test_antipattern_manifest_is_isolated_and_marked():
    m = _load(OVERWIDE)
    assert m["hub"] is False
    assert m["governance"]["public_shareable"] is False
    assert "gold_public_health_person" in m["gold_tables"]
    assert m["workspace"] != _load(GOVERNED).get(
        "workspace", "UC - Public Health Safe Sharing"
    )
    text = (m["description"] + str(m["report"])).lower()
    assert "anti-pattern" in text and "never" in text and "publish to web" in text


def test_pre_share_gate_passes_governed_and_fails_antipattern():
    from scripts.demo_deploy import governance, manifest

    ok = governance.offline_gate(manifest.load_by_id("public-health-safe-sharing"))
    assert ok.ok, ok.findings
    bad = governance.offline_gate(
        manifest.load_by_id("public-health-overwide-antipattern")
    )
    assert not bad.ok
    blob = " ".join(bad.findings)
    for column in ("ssn", "email", "payment_card_number", "birth_date"):
        assert column in blob, column
    assert os.environ.get("FABRIC_POC_HASH_SALT")
