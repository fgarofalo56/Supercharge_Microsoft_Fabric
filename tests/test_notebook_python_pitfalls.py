"""Static guard: Python-vs-PySpark pitfalls in manifest notebooks.

(a) ``from pyspark.sql.functions import *`` (or an explicit ``max``/``min``/
    ``sum``/``abs``/``round`` import) shadows the Python builtin. Spark's
    ``max``/``min``/``sum``/``abs`` take ONE column, so a call with 2+
    positional arguments (``max(a, 1)``) or on a plain list / generator
    raises ``TypeError`` at run time. ``round(col, n)`` is valid Spark, so it is
    only flagged when the first argument is clearly a plain Python value.
(b) ``ruff --select F821`` catches undefined names; Fabric-provided globals are
    allow-listed.

No pyspark import: this is an AST/text scan.
"""

from __future__ import annotations

import ast
import json
import subprocess
import sys
from pathlib import Path

import pytest

from scripts.demo_deploy.manifest import REPO_ROOT, list_ids, load_by_id

SHADOWABLE = {"max", "min", "sum", "abs", "round"}
ONE_ARG_ONLY = {"max", "min", "sum", "abs"}
PYSPARK_FUNCTIONS = "pyspark.sql.functions"

# Names the Fabric / Synapse runtime injects into the notebook namespace.
FABRIC_GLOBALS = {
    "spark",
    "sc",
    "display",
    "displayHTML",
    "notebookutils",
    "mssparkutils",
    "dbutils",
    "sqlContext",
}


def _shadowed_names(tree: ast.Module) -> set[str]:
    """Builtin names rebound by a pyspark.sql.functions import."""
    shadowed: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module == PYSPARK_FUNCTIONS:
            for alias in node.names:
                if alias.name == "*":
                    shadowed |= SHADOWABLE
                elif alias.name in SHADOWABLE and alias.asname in (None, alias.name):
                    shadowed.add(alias.name)
    return shadowed


def _is_plain_python(node: ast.AST) -> bool:
    """True when the expression is certainly not a Spark Column."""
    if isinstance(node, ast.Constant):
        return not isinstance(node.value, str)
    if isinstance(node, (ast.List, ast.Tuple, ast.Set, ast.GeneratorExp, ast.ListComp, ast.SetComp)):
        return True
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in {"len", "int", "float"}:
        return True
    if isinstance(node, ast.BinOp):
        return _is_plain_python(node.left) and _is_plain_python(node.right)
    return False


def shadowed_builtin_misuse(source: str) -> list[tuple[int, str]]:
    """Return (line, message) for builtin-style calls to a pyspark-shadowed name."""
    tree = ast.parse(source)
    shadowed = _shadowed_names(tree)
    hits: list[tuple[int, str]] = []
    for node in ast.walk(tree):
        if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)):
            continue
        name = node.func.id
        if name not in shadowed:
            continue
        args = node.args
        if name in ONE_ARG_ONLY:
            if len(args) >= 2:
                hits.append((node.lineno, f"{name}() with {len(args)} positional args"))
            elif len(args) == 1 and _is_plain_python(args[0]):
                hits.append((node.lineno, f"{name}() on a plain Python value"))
        elif name == "round" and args and _is_plain_python(args[0]):
            hits.append((node.lineno, "round() on a plain Python value"))
    return sorted(hits)


def undefined_names(path: Path) -> list[tuple[int, str]]:
    """Run ruff F821 on a file; drop Fabric-provided globals."""
    proc = subprocess.run(
        [
            sys.executable, "-m", "ruff", "check", "--select", "F821", "--no-cache",
            "--output-format", "json", "--isolated", str(path),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode not in (0, 1):
        raise RuntimeError(f"ruff failed on {path}: {proc.stderr}")
    out: list[tuple[int, str]] = []
    for item in json.loads(proc.stdout or "[]"):
        msg = item["message"]
        name = msg.split("`")[1] if "`" in msg else msg
        if name not in FABRIC_GLOBALS:
            out.append((item["location"]["row"], name))
    return out


def _manifest_notebooks() -> list[str]:
    seen: set[str] = set()
    for uc_id in list_ids():
        for names in load_by_id(uc_id).notebooks.values():
            seen.update(names)
    return sorted(seen)


NOTEBOOKS = _manifest_notebooks()


def test_detector_flags_two_arg_max():
    bad = "from pyspark.sql.functions import *\nx = max(a + b, 1)\n"
    assert shadowed_builtin_misuse(bad) == [(2, "max() with 2 positional args")]


def test_detector_flags_explicit_import_and_plain_list():
    bad = "from pyspark.sql.functions import max, min\ny = min([1, 2])\nz = max(a, b, c)\n"
    assert [h[0] for h in shadowed_builtin_misuse(bad)] == [2, 3]


def test_detector_flags_round_on_plain_number():
    bad = "from pyspark.sql.functions import round\nr = round(3.14159, 2)\n"
    assert shadowed_builtin_misuse(bad) == [(2, "round() on a plain Python value")]


def test_detector_allows_spark_usage():
    good = (
        "from pyspark.sql.functions import col, max, min, round, sum\n"
        'df.agg(max("a"), min(col("b")), round(sum("c"), 2), round(col("d"), 2))\n'
    )
    assert shadowed_builtin_misuse(good) == []


def test_detector_allows_builtins_module_and_unshadowed():
    good = "import builtins\nfrom pyspark.sql.functions import *\nx = builtins.max(a, 1)\n"
    assert shadowed_builtin_misuse(good) == []
    assert shadowed_builtin_misuse("x = max(a, 1)\n") == []


def test_undefined_name_detector(tmp_path: Path):
    bad = tmp_path / "bad.py"
    bad.write_text("df = spark.range(1)\ndisplay(df)\nprint(undefined_thing)\n", encoding="utf-8")
    assert undefined_names(bad) == [(3, "undefined_thing")]


def test_manifest_notebooks_found():
    assert NOTEBOOKS


@pytest.mark.parametrize("notebook", NOTEBOOKS)
def test_no_shadowed_builtin_misuse(notebook: str):
    text = (Path(REPO_ROOT) / notebook).read_text(encoding="utf-8")
    hits = shadowed_builtin_misuse(text)
    assert hits == [], f"{notebook}: builtin semantics on a pyspark-shadowed name: {hits}"


@pytest.mark.parametrize("notebook", NOTEBOOKS)
def test_no_undefined_names(notebook: str):
    hits = undefined_names(Path(REPO_ROOT) / notebook)
    assert hits == [], f"{notebook}: undefined names: {hits}"
