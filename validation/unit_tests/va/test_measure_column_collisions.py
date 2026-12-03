"""Contract: no measure name equals (case-insensitively) a column of its own table.

Power BI rejects such a semantic model at live deploy time. The toolkit keeps gold column names
verbatim, so only an exact case-insensitive match collides. Gold columns are derived without a Fabric
connection from the gold notebooks (alias / withColumn / select lists) plus every table[column]
reference in the manifest. Per-table attribution from notebooks is unreliable, so the notebook columns
are compared as a union (stricter); manifest references are attributed per table.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from scripts.demo_deploy import manifest

REPO = Path(__file__).resolve().parents[3]

_ALIAS = re.compile(r"""\.alias\(\s*["']([A-Za-z_]\w*)["']\s*\)""")
_WITHCOL = re.compile(r"""\.withColumn\(\s*["']([A-Za-z_]\w*)["']""")
_SELECT = re.compile(r"""\.select\(([^()]*)\)""")
_STR = re.compile(r"""["']([A-Za-z_]\w*)["']""")
_REF = re.compile(r"""([A-Za-z_]\w*)\[([A-Za-z_]\w*)\]""")

USE_CASES = manifest.load_all()


def _notebook_columns(uc: manifest.UseCase) -> set[str]:
    cols: set[str] = set()
    for rel in uc.notebooks.get("gold", []):
        text = (REPO / rel).read_text(encoding="utf-8")
        cols.update(_ALIAS.findall(text))
        cols.update(_WITHCOL.findall(text))
        for args in _SELECT.findall(text):
            if "col(" not in args and "F." not in args:
                cols.update(_STR.findall(args))
    return cols


def _manifest_columns(uc: manifest.UseCase) -> dict[str, set[str]]:
    per_table: dict[str, set[str]] = {t: set() for t in uc.gold_tables}
    for m in uc.measures:
        for table, column in _REF.findall(m.expression):
            per_table.setdefault(table, set()).add(column)
    v = uc.visual
    if v is not None:
        cat_table = getattr(v, "category_table", None)
        if cat_table:
            per_table.setdefault(cat_table, set()).update(
                getattr(v, "table_columns", None) or []
            )
            col = getattr(v, "category_column", None)
            if col:
                per_table[cat_table].add(col)
    return per_table


def _cases() -> list[tuple[str, str, str]]:
    return [(uc.id, m.name, m.table) for uc in USE_CASES for m in uc.measures]


@pytest.mark.parametrize(("uc_id", "measure", "table"), _cases())
def test_measure_name_does_not_collide_with_column(
    uc_id: str, measure: str, table: str
) -> None:
    uc = next(u for u in USE_CASES if u.id == uc_id)
    columns = _notebook_columns(uc) | _manifest_columns(uc).get(table, set())
    lowered = {c.lower() for c in columns}
    assert measure.lower() not in lowered, (
        f"{uc_id}: measure '{measure}' on {table} collides with a column of the same name "
        f"(Power BI rejects it); rename the measure, e.g. 'Total {measure}'"
    )
