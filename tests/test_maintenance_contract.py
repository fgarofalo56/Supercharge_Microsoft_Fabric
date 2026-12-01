"""Static guard: manifest notebooks must not issue raw ``OPTIMIZE ... ZORDER BY``.

Delta rejects Z-ordering on partition columns (DELTA_ZORDERING_ON_PARTITION_COLUMN),
so every Z-order goes through the notebook-local ``optimize_table`` helper, which
filters partition columns out. No pyspark import: this is a text scan.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from scripts.demo_deploy.manifest import REPO_ROOT, list_ids, load_by_id

ZORDER_RE = re.compile(r"ZORDER\s+BY", re.IGNORECASE)
HELPER_DEF = "def optimize_table("


def raw_zorder_lines(text: str) -> list[int]:
    """Return 1-based line numbers with ZORDER BY outside the optimize_table definition."""
    hits: list[int] = []
    in_helper = False
    for no, line in enumerate(text.splitlines(), start=1):
        if line.startswith(HELPER_DEF):
            in_helper = True
            continue
        if in_helper and line.strip() and not line.startswith((" ", "\t")):
            in_helper = False
        if not in_helper and ZORDER_RE.search(line):
            hits.append(no)
    return hits


def _manifest_notebooks() -> list[str]:
    seen: set[str] = set()
    for uc_id in list_ids():
        for names in load_by_id(uc_id).notebooks.values():
            seen.update(names)
    return sorted(seen)


NOTEBOOKS = _manifest_notebooks()


def test_detector_flags_raw_zorder():
    bad = 'spark.sql(f"OPTIMIZE {t} ZORDER BY (fiscal_year)")\n'
    assert raw_zorder_lines(bad) == [1]


def test_detector_allows_helper_only():
    good = (
        "def optimize_table(table, zorder_cols=None):\n"
        '    spark.sql(f"OPTIMIZE {table}" + f" ZORDER BY ({cols})")\n'
        "\n"
        'optimize_table(t, ["fiscal_year"])\n'
    )
    assert raw_zorder_lines(good) == []


def test_detector_resumes_after_helper():
    text = (
        "def optimize_table(table):\n"
        '    spark.sql("OPTIMIZE x ZORDER BY (a)")\n'
        "\n"
        'spark.sql("OPTIMIZE y ZORDER BY (b)")\n'
    )
    assert raw_zorder_lines(text) == [4]


def test_manifest_notebooks_found():
    assert NOTEBOOKS


@pytest.mark.parametrize("notebook", NOTEBOOKS)
def test_no_raw_zorder(notebook: str):
    path = Path(REPO_ROOT) / notebook
    text = path.read_text(encoding="utf-8")
    assert raw_zorder_lines(text) == [], f"{notebook}: raw ZORDER BY; use optimize_table()"
