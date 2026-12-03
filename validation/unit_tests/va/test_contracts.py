"""Auto-discovered contract tests for VA use-case manifests.

Parametrized over ``scripts/demo_deploy/usecases/va-*.yaml``. With no VA manifests
the parametrized tests collect zero cases and the module still passes (sentinel
test below). Static only: no Spark, no network.
"""

from __future__ import annotations

import ast
import re
from pathlib import Path

import pytest
import yaml

from generators.va import _dims

REPO_ROOT = Path(__file__).resolve().parents[3]
MANIFEST_DIR = REPO_ROOT / "scripts" / "demo_deploy" / "usecases"
DOCS_DIR = REPO_ROOT / "docs" / "use-cases" / "va"
LAYERS = ("bronze", "silver", "gold")

FLAGSHIPS = frozenset(
    {
        "va-claims-document-intelligence",
        "va-disability-claims-backlog",
        "va-gi-bill-education",
        "va-health-access-wait-times",
        "va-community-care",
        "va-pact-act-toxic-exposure",
        "va-homelessness-hud-vash",
        "va-population-health-synthea",
        "va-cemetery-operations",
        "va-budget-execution",
    }
)

MANIFEST_PATHS = sorted(MANIFEST_DIR.glob("va-*.yaml"))
MANIFEST_IDS = [p.stem for p in MANIFEST_PATHS]

NOTEBOOK_PATH = re.compile(r"^notebooks/(bronze|silver|gold)/(\d{2})_[\w]+\.py$")
GOLD_SHORT = re.compile(r"^gold_va_([a-z0-9]+)_")
LAYER_PREFIX = re.compile(r"^lh_(?:bronze|silver|gold)\.", re.IGNORECASE)
TABLE_NAME = re.compile(r"^[a-z_][a-z0-9_]*$")
SQL_READ = re.compile(
    r"\b(?:FROM|JOIN)\s+`?((?:lh_(?:bronze|silver|gold)\.)(?:dbo\.)?[A-Za-z_]\w*)`?",
    re.IGNORECASE,
)
SQL_WRITE = re.compile(
    r"\b(?:CREATE\s+(?:OR\s+REPLACE\s+)?(?:TEMP(?:ORARY)?\s+)?(?:TABLE|VIEW)\s+"
    r"(?:IF\s+NOT\s+EXISTS\s+)?|INSERT\s+(?:INTO|OVERWRITE)\s+(?:TABLE\s+)?"
    r"|MERGE\s+INTO\s+)`?([A-Za-z_][\w.]*)`?",
    re.IGNORECASE,
)


# --------------------------------------------------------------------------
# Static notebook parser (same approach as tests/test_use_case_contracts.py)
# --------------------------------------------------------------------------


def normalize_table(name: str) -> str | None:
    n = name.strip().strip("`").strip()
    m = re.search(r"/Tables/(?:dbo/)?([^/]+)/?$", n)
    if m:
        n = m.group(1)
    elif n.lower().startswith("tables/"):
        n = n[len("tables/") :].removeprefix("dbo/").strip("/")
    n = LAYER_PREFIX.sub("", n)
    if n.lower().startswith("dbo."):
        n = n[4:]
    n = n.strip("`").lower()
    return n if TABLE_NAME.match(n) else None


class _Collector(ast.NodeVisitor):
    def __init__(self) -> None:
        self.scalars: dict[str, set[str]] = {}
        self.reads: list[ast.expr] = []
        self.writes: list[ast.expr] = []
        self.sql: list[str] = []

    def values(self, node: ast.expr | None) -> set[str]:
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            return {node.value}
        if isinstance(node, ast.Name):
            return set(self.scalars.get(node.id, set()))
        if isinstance(node, ast.JoinedStr):
            out = {""}
            for part in node.values:
                if isinstance(part, ast.Constant):
                    opts = {str(part.value)}
                elif isinstance(part, ast.FormattedValue):
                    opts = self.values(part.value) or {"{?}"}
                else:
                    opts = {"{?}"}
                out = {a + b for a in out for b in opts}
            return out
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
            return {
                a + b for a in self.values(node.left) for b in self.values(node.right)
            }
        return set()

    def visit_Assign(self, node: ast.Assign) -> None:
        for target in node.targets:
            if isinstance(target, ast.Name):
                if isinstance(node.value, (ast.List, ast.Tuple)):
                    for elt in node.value.elts:
                        self.scalars.setdefault(target.id, set()).update(
                            self.values(elt)
                        )
                else:
                    vals = self.values(node.value)
                    if vals:
                        self.scalars.setdefault(target.id, set()).update(vals)
        self.generic_visit(node)

    def visit_For(self, node: ast.For) -> None:
        if isinstance(node.target, ast.Name):
            if isinstance(node.iter, (ast.List, ast.Tuple)):
                for elt in node.iter.elts:
                    self.scalars.setdefault(node.target.id, set()).update(
                        self.values(elt)
                    )
            elif isinstance(node.iter, ast.Name):
                self.scalars.setdefault(node.target.id, set()).update(
                    self.scalars.get(node.iter.id, set())
                )
        self.generic_visit(node)

    def visit_Call(self, node: ast.Call) -> None:
        func = node.func
        if isinstance(func, ast.Attribute) and node.args:
            arg = node.args[0]
            if func.attr in (
                "saveAsTable",
                "insertInto",
                "createOrReplaceTempView",
                "createTempView",
                "save",
            ):
                self.writes.append(arg)
            elif func.attr in ("table", "load"):
                self.reads.append(arg)
            elif func.attr == "sql":
                self.sql.extend(self.values(arg))
        self.generic_visit(node)


def _magic_sql(source: str) -> list[str]:
    cells: list[str] = []
    cur: list[str] | None = None
    for line in source.splitlines():
        if line.startswith("# COMMAND ----------"):
            if cur:
                cells.append("\n".join(cur))
            cur = None
        elif line.startswith("# MAGIC %sql"):
            cur = []
        elif line.startswith("# MAGIC") and cur is not None:
            cur.append(line[len("# MAGIC") :].strip())
    if cur:
        cells.append("\n".join(cur))
    return cells


def parse_notebook_source(source: str) -> tuple[set[str], set[str]]:
    """Return (reads, writes): Delta tables a notebook reads and writes."""
    tree = ast.parse(source)
    first = _Collector()
    first.visit(tree)
    col = _Collector()
    col.scalars = first.scalars  # constants defined after first use
    col.visit(tree)
    reads: set[str] = set()
    writes: set[str] = set()
    for node in col.writes:
        for v in col.values(node):
            if "/" not in v or "Tables/" in v:
                n = normalize_table(v)
                if n:
                    writes.add(n)
    for node in col.reads:
        for v in col.values(node):
            if "/" in v and "Tables/" not in v:
                continue
            n = normalize_table(v)
            if n:
                reads.add(n)
    for sql in [*col.sql, *_magic_sql(source)]:
        for m in SQL_READ.finditer(sql):
            n = normalize_table(m.group(1))
            if n:
                reads.add(n)
        for m in SQL_WRITE.finditer(sql):
            n = normalize_table(m.group(1))
            if n:
                writes.add(n)
    return reads, writes


# --------------------------------------------------------------------------
# Manifest loading
# --------------------------------------------------------------------------


def _load(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _slug(manifest_id: str) -> str:
    return manifest_id.removeprefix("va-")


def _agent(manifest: dict) -> dict:
    return manifest.get("agent") or {}


def _short(manifest: dict) -> str | None:
    for table in manifest.get("gold_tables", []):
        m = GOLD_SHORT.match(table)
        if m:
            return m.group(1)
    return None


def _layer_paths(manifest: dict, layer: str) -> list[str]:
    return list((manifest.get("notebooks") or {}).get(layer) or [])


@pytest.fixture(params=MANIFEST_PATHS, ids=MANIFEST_IDS)
def manifest(request: pytest.FixtureRequest) -> dict:
    return _load(request.param)


# --------------------------------------------------------------------------
# Tests
# --------------------------------------------------------------------------


def test_contract_suite_is_collected() -> None:
    """Sentinel: passes with zero VA manifests; documents what is being checked."""
    assert all(p.name.startswith("va-") for p in MANIFEST_PATHS)
    assert len(FLAGSHIPS) == 10


def test_va_short_prefixes_unique_across_manifests() -> None:
    seen: dict[str, str] = {}
    for path in MANIFEST_PATHS:
        short = _short(_load(path))
        assert short, f"{path.name}: no gold table matching gold_va_<short>_*"
        assert short not in seen, f"va_{short} used by {seen[short]} and {path.stem}"
        seen[short] = path.stem


def test_doc_exists_with_required_content(manifest: dict) -> None:
    doc = DOCS_DIR / f"{_slug(manifest['id'])}.md"
    assert doc.is_file(), f"missing {doc.relative_to(REPO_ROOT)}"
    text = doc.read_text(encoding="utf-8")
    assert _dims.DISCLAIMER in text, "doc is missing the verbatim disclaimer"
    assert "All data is synthetic" in text
    assert re.search(r'!!!\s+\w+\s+"Deploy this demo"', text), (
        "no 'Deploy this demo' admonition"
    )
    assert "```mermaid" in text, "no mermaid block"


def test_notebooks_share_one_number(manifest: dict) -> None:
    numbers: set[str] = set()
    for layer in LAYERS:
        paths = _layer_paths(manifest, layer)
        assert paths, f"no {layer} notebook"
        for rel in paths:
            m = NOTEBOOK_PATH.match(rel)
            assert m and m.group(1) == layer, f"bad {layer} notebook path {rel}"
            assert (REPO_ROOT / rel).is_file(), f"missing {rel}"
            numbers.add(m.group(2))
    assert len(numbers) == 1, f"notebooks do not share one NN: {sorted(numbers)}"


def test_table_names_use_va_prefix(manifest: dict) -> None:
    short = _short(manifest)
    assert short, "gold_tables need the gold_va_<short>_ prefix"
    for table in manifest["gold_tables"]:
        assert table.startswith(f"gold_va_{short}_"), table
    for layer in LAYERS:
        for rel in _layer_paths(manifest, layer):
            _, writes = parse_notebook_source(
                (REPO_ROOT / rel).read_text(encoding="utf-8")
            )
            for table in writes:
                if table.startswith(("bronze_", "silver_", "gold_")):
                    assert table.startswith(f"{layer}_va_{short}_"), (
                        f"{rel} writes {table}; expected {layer}_va_{short}_*"
                    )


def test_agent_fewshots_and_disclaimer(manifest: dict) -> None:
    agent = _agent(manifest)
    fewshots = agent.get("fewshots") or []
    minimum = 4 if manifest["id"] in FLAGSHIPS else 3
    assert len(fewshots) >= minimum, f"{len(fewshots)} few-shots, need >= {minimum}"
    assert _dims.DISCLAIMER in (agent.get("instructions") or ""), (
        "agent instructions are missing the verbatim disclaimer"
    )


def test_reads_are_written_upstream(manifest: dict) -> None:
    written: set[str] = set()
    problems: list[str] = []
    for layer in LAYERS:
        for rel in _layer_paths(manifest, layer):
            reads, writes = parse_notebook_source(
                (REPO_ROOT / rel).read_text(encoding="utf-8")
            )
            written |= writes
            if layer == "bronze":
                continue
            missing = sorted(reads - written)
            if missing:
                problems.append(f"{rel} reads never-written table(s): {missing}")
    assert not problems, "\n".join(problems)


# -- parser self-tests (run even with zero manifests) ----------------------


def test_parser_handles_common_patterns() -> None:
    src = """
SRC = "lh_bronze.bronze_va_x_events"
TARGET = "lh_silver.silver_va_x_clean"
df = spark.table(SRC)
df2 = spark.sql("SELECT * FROM lh_silver.silver_va_x_a a JOIN lh_silver.silver_va_x_b b ON 1=1")
df.write.format("delta").saveAsTable(TARGET)
spark.sql("CREATE OR REPLACE TABLE lh_gold.gold_va_x_kpi AS SELECT 1")
"""
    reads, writes = parse_notebook_source(src)
    assert reads == {"bronze_va_x_events", "silver_va_x_a", "silver_va_x_b"}
    assert writes == {"silver_va_x_clean", "gold_va_x_kpi"}
