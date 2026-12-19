"""Static contract tests for the use-case demo chains (PRP use-case-demo-deployments, AC6).

For every use case (18 docs-site use cases plus the casino core POC) this parses
the bronze/silver/gold notebooks *statically* (no Spark, no network) and asserts:

(a) every Delta table a silver or gold notebook reads is written by a notebook
    earlier in (or the same as) the chain, and
(b) every bronze ``Files/output/<file>`` input is a file ``generate.py`` emits for
    the use case's dataset keys, and no bronze notebook reads from a non-canonical
    ``Files/landing/...`` path.

A use case is ``xfail(strict=False)`` until ``scripts/demo_deploy/usecases/<id>.yaml``
exists. The item that fixes a chain adds the manifest, which turns the xfail into a
hard requirement. Nothing here edits notebooks.
"""

from __future__ import annotations

import ast
import re
from dataclasses import dataclass, field
from pathlib import Path

import generate
import pytest

REPO = Path(__file__).resolve().parents[1]
NOTEBOOKS = REPO / "notebooks"
MANIFEST_DIR = REPO / "scripts" / "demo_deploy" / "usecases"

LAYER_PREFIX = re.compile(r"^(?:lh_(?:bronze|silver|gold)\.)", re.IGNORECASE)
TABLE_NAME = re.compile(r"^[a-z_][a-z0-9_]*$")
TARGET_VAR = re.compile(
    r"TARGET|TABLE|OUTPUT|SINK|DEST|GOLD|SILVER|BRONZE", re.IGNORECASE
)
FILES_REF = re.compile(r"Files/(output|landing)/([^\s\"'{}]*)")
SQL_PREFIXED_READ = re.compile(
    r"\b(?:FROM|JOIN)\s+`?((?:lh_(?:bronze|silver|gold)\.)(?:dbo\.)?[A-Za-z_][\w]*)`?",
    re.IGNORECASE,
)
SQL_WRITE = re.compile(
    r"\b(?:CREATE\s+(?:OR\s+REPLACE\s+)?(?:TEMP(?:ORARY)?\s+)?(?:TABLE|VIEW)\s+(?:IF\s+NOT\s+EXISTS\s+)?"
    r"|INSERT\s+(?:INTO|OVERWRITE)\s+(?:TABLE\s+)?"
    r"|MERGE\s+INTO\s+)`?([A-Za-z_][\w.]*)`?",
    re.IGNORECASE,
)


# --------------------------------------------------------------------------
# Use-case table: id -> dataset keys + ordered notebooks (relative to notebooks/)
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class UseCase:
    id: str
    keys: tuple[str, ...]
    bronze: tuple[str, ...]
    silver: tuple[str, ...]
    gold: tuple[str, ...]

    @property
    def chain(self) -> list[str]:
        return [*self.bronze, *self.silver, *self.gold]


def _uc(
    id_: str,
    keys: tuple[str, ...],
    b: tuple[str, ...],
    s: tuple[str, ...],
    g: tuple[str, ...],
) -> UseCase:
    return UseCase(
        id_,
        keys,
        tuple(f"bronze/{n}.py" for n in b),
        tuple(f"silver/{n}.py" for n in s),
        tuple(f"gold/{n}.py" for n in g),
    )


_DOJ = (("18_bronze_doj",), ("18_silver_doj",), ("19_gold_doj_analytics",))

USE_CASES: tuple[UseCase, ...] = (
    _uc("federal-justice-analytics", ("doj",), *_DOJ),
    _uc("antitrust-analytics", ("doj",), *_DOJ),
    _uc(
        "transportation-safety-analytics",
        ("dot_faa",),
        ("08_bronze_dot_faa",),
        ("08_silver_dot_faa",),
        ("08_gold_dot_faa_analytics",),
    ),
    _uc(
        "agricultural-analytics",
        ("usda",),
        ("12_bronze_usda",),
        ("12_silver_usda",),
        ("12_gold_usda_analytics",),
    ),
    _uc(
        "small-business-lending-analytics",
        ("sba",),
        ("13_bronze_sba",),
        ("13_silver_sba",),
        ("13_gold_sba_analytics",),
    ),
    _uc(
        "weather-climate-analytics",
        ("noaa",),
        ("14_bronze_noaa",),
        ("14_silver_noaa",),
        ("14_gold_noaa_analytics",),
    ),
    _uc(
        "environmental-compliance-analytics",
        ("epa",),
        ("15_bronze_epa",),
        ("15_silver_epa",),
        ("15_gold_epa_analytics",),
    ),
    _uc(
        "natural-resources-analytics",
        ("doi",),
        ("16_bronze_doi",),
        ("16_silver_doi",),
        ("16_gold_doi_analytics",),
    ),
    _uc(
        "tribal-health-analytics",
        ("tribal_health",),
        ("07_bronze_tribal_health",),
        ("07_silver_tribal_health",),
        ("07_gold_tribal_health_360",),
    ),
    _uc(
        "commercial-healthcare-operations",
        ("healthcare",),
        ("50_healthcare_admissions",),
        ("50_healthcare_cleansed",),
        ("50_healthcare_kpis",),
    ),
    _uc(
        "pharma-clinical-trials",
        ("pharma",),
        ("57_pharma_trials",),
        ("57_pharma_validated",),
        ("57_pharma_outcomes",),
    ),
    _uc(
        "financial-fraud-detection",
        ("financial",),
        ("51_financial_transactions",),
        ("51_financial_enriched",),
        ("51_financial_fraud_scoring",),
    ),
    _uc(
        "insurance-claims-analytics",
        ("insurance",),
        ("52_insurance_claims",),
        ("52_insurance_validated",),
        ("52_insurance_predictions",),
    ),
    _uc(
        "manufacturing-predictive-maintenance",
        ("manufacturing",),
        ("54_manufacturing_sensors",),
        ("54_manufacturing_aggregated",),
        ("54_manufacturing_oee",),
    ),
    _uc(
        "energy-grid-analytics",
        ("energy",),
        ("55_energy_meters",),
        ("55_energy_validated",),
        ("55_energy_grid_kpis",),
    ),
    _uc(
        "retail-demand-forecasting",
        ("retail",),
        ("53_retail_pos",),
        ("53_retail_cleansed",),
        ("53_retail_demand_forecast",),
    ),
    _uc(
        "telecom-churn-network",
        ("telecom",),
        ("56_telecom_cdr",),
        ("56_telecom_enriched",),
        ("56_telecom_churn",),
    ),
    _uc(
        "media-audience-analytics",
        ("media",),
        ("58_media_events",),
        ("58_media_sessions",),
        ("58_media_recommendations",),
    ),
    _uc(
        "casino",
        (
            "slot_telemetry",
            "player_profile",
            "financial_txn",
            "compliance_filings",
            "table_games",
            "security_events",
        ),
        (
            "01_bronze_slot_telemetry",
            "02_bronze_player_profile",
            "03_bronze_financial_txn",
            "04_bronze_compliance",
            "05_bronze_table_games",
            "06_bronze_security_events",
        ),
        (
            "01_silver_slot_cleansed",
            "02_silver_player_master",
            "03_silver_table_enriched",
            "04_silver_financial_reconciled",
            "05_silver_security_enriched",
            "06_silver_compliance_validated",
        ),
        (
            "00_gold_dim_tables",
            "01_gold_slot_performance",
            "02_gold_player_360",
            "03_gold_compliance_reporting",
            "04_gold_table_analytics",
            "05_gold_financial_summary",
            "06_gold_security_dashboard",
            "07_gold_player_slot_daily",
            "08_gold_player_table_daily",
        ),
    ),
    _uc(
        "sap-sales-finance-migration",
        ("sap_erp",),
        ("91_sap_erp_extract",),
        ("91_sap_erp_conformed",),
        ("91_sap_calc_views",),
    ),
)


def _case_params() -> list:
    params = []
    for uc in USE_CASES:
        marks = []
        if not (MANIFEST_DIR / f"{uc.id}.yaml").exists():
            marks.append(
                pytest.mark.xfail(
                    strict=False,
                    reason=f"no scripts/demo_deploy/usecases/{uc.id}.yaml yet; chain not fixed",
                )
            )
        params.append(pytest.param(uc, id=uc.id, marks=marks))
    return params


# --------------------------------------------------------------------------
# Static notebook parser
# --------------------------------------------------------------------------


def normalize_table(name: str) -> str | None:
    """Normalize a table reference; return None when it isn't a plain table name."""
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


@dataclass
class NotebookTables:
    reads: set[str] = field(default_factory=set)
    writes: set[str] = field(default_factory=set)
    unresolved_reads: int = 0


class _Collector(ast.NodeVisitor):
    def __init__(self) -> None:
        self.scalars: dict[str, set[str]] = {}
        self.dicts: dict[str, dict[str, str]] = {}
        self.reads_raw: list[ast.expr] = []
        self.writes_raw: list[ast.expr] = []
        self.sql_texts: list[str] = []
        self.strings: list[str] = []

    # -- constants ------------------------------------------------------
    def _str_values(self, node: ast.expr | None) -> set[str]:
        if node is None:
            return set()
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            return {node.value}
        if isinstance(node, ast.JoinedStr):
            return self._render_fstring(node)
        if isinstance(node, ast.Call):
            return self._call_values(node)
        if isinstance(node, ast.Name):
            return set(self.scalars.get(node.id, set()))
        if isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name):
            key = node.slice
            if isinstance(key, ast.Constant) and isinstance(key.value, str):
                d = self.dicts.get(node.value.id, {})
                if key.value in d:
                    return {d[key.value]}
            return set()
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
            left, right = self._str_values(node.left), self._str_values(node.right)
            return {a + b for a in left for b in right}
        return set()

    _ARG_GETTERS = {"_get_arg", "get_arg", "getArgument", "get", "getOrDefault"}
    _STR_METHODS = {"lower": str.lower, "upper": str.upper, "strip": str.strip}

    def _call_values(self, node: ast.Call) -> set[str]:
        func = node.func
        fname = func.id if isinstance(func, ast.Name) else getattr(func, "attr", "")
        if fname in self._ARG_GETTERS and len(node.args) >= 2:
            return self._str_values(node.args[1])  # the default value
        if (
            isinstance(func, ast.Attribute)
            and func.attr in self._STR_METHODS
            and not node.args
        ):
            method = self._STR_METHODS[func.attr]
            return {method(v) for v in self._str_values(func.value)}
        return set()

    def _render_fstring(self, node: ast.JoinedStr) -> set[str]:
        results = {""}
        for part in node.values:
            if isinstance(part, ast.Constant):
                options = {str(part.value)}
            elif isinstance(part, ast.FormattedValue):
                options = self._str_values(part.value) or {"{?}"}
            else:
                options = {"{?}"}
            results = {r + o for r in results for o in options}
        return results

    def visit_Assign(self, node: ast.Assign) -> None:
        for target in node.targets:
            if isinstance(target, ast.Name):
                if isinstance(node.value, ast.Dict):
                    d: dict[str, str] = {}
                    for k, v in zip(node.value.keys, node.value.values, strict=False):
                        if isinstance(k, ast.Constant) and isinstance(k.value, str):
                            vals = self._str_values(v)
                            if len(vals) == 1:
                                d[k.value] = next(iter(vals))
                    if d:
                        self.dicts.setdefault(target.id, {}).update(d)
                elif isinstance(node.value, (ast.List, ast.Tuple)):
                    for elt in node.value.elts:
                        self.scalars.setdefault(target.id, set()).update(
                            self._str_values(elt)
                        )
                else:
                    vals = self._str_values(node.value)
                    if vals:
                        self.scalars.setdefault(target.id, set()).update(vals)
        self.generic_visit(node)

    def visit_For(self, node: ast.For) -> None:
        it = node.iter
        if isinstance(node.target, ast.Name):
            if isinstance(it, (ast.List, ast.Tuple)):
                for elt in it.elts:
                    self.scalars.setdefault(node.target.id, set()).update(
                        self._str_values(elt)
                    )
            elif isinstance(it, ast.Name):
                self.scalars.setdefault(node.target.id, set()).update(
                    self.scalars.get(it.id, set())
                )
        elif isinstance(node.target, ast.Tuple) and isinstance(
            it, (ast.List, ast.Tuple)
        ):
            for row in it.elts:
                if isinstance(row, ast.Tuple):
                    for tgt, elt in zip(node.target.elts, row.elts, strict=False):
                        if isinstance(tgt, ast.Name):
                            self.scalars.setdefault(tgt.id, set()).update(
                                self._str_values(elt)
                            )
        elif (
            isinstance(node.target, ast.Tuple)
            and len(node.target.elts) == 2
            and isinstance(it, ast.Call)
            and isinstance(it.func, ast.Attribute)
            and it.func.attr == "items"
            and isinstance(it.func.value, ast.Name)
        ):
            d = self.dicts.get(it.func.value.id, {})
            k, v = node.target.elts
            if isinstance(k, ast.Name):
                self.scalars.setdefault(k.id, set()).update(d.keys())
            if isinstance(v, ast.Name):
                self.scalars.setdefault(v.id, set()).update(d.values())
        self.generic_visit(node)

    # -- calls ----------------------------------------------------------
    def visit_Call(self, node: ast.Call) -> None:
        func = node.func
        if isinstance(func, ast.Attribute) and node.args:
            name, arg = func.attr, node.args[0]
            if (
                name in ("saveAsTable", "insertInto")
                or name
                in (
                    "createOrReplaceTempView",
                    "createTempView",
                    "createGlobalTempView",
                    "registerTempTable",
                )
                or name == "save"
            ):
                self.writes_raw.append(arg)
            elif name == "table" or name == "load":
                self.reads_raw.append(arg)
            elif name == "sql":
                self.sql_texts.extend(self._str_values(arg))
        elif isinstance(func, ast.Attribute) and func.attr == "toTable":
            pass
        self.generic_visit(node)

    def visit_Constant(self, node: ast.Constant) -> None:
        if isinstance(node.value, str):
            self.strings.append(node.value)

    def visit_JoinedStr(self, node: ast.JoinedStr) -> None:
        self.strings.extend(self._render_fstring(node))
        self.generic_visit(node)


def _magic_sql_cells(source: str) -> list[str]:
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


def parse_notebook_source(source: str) -> NotebookTables:
    """Extract Delta tables read and written by a Databricks-format notebook."""
    tree = ast.parse(source)
    col = _Collector()
    col.visit(tree)
    # second pass: constants defined after first use (functions defined before consts)
    col2 = _Collector()
    col2.scalars, col2.dicts = col.scalars, col.dicts
    col2.visit(tree)
    col = col2

    result = NotebookTables()

    def _path_or_table(raw: str, *, only_tables_path: bool) -> str | None:
        if only_tables_path and "Tables/" not in raw:
            return None
        return normalize_table(raw)

    for node in col.writes_raw:
        vals = col._str_values(node)
        if vals:
            for v in vals:
                n = (
                    _path_or_table(v, only_tables_path=False)
                    if "/" not in v or "Tables/" in v
                    else None
                )
                if n:
                    result.writes.add(n)
        else:
            # function-parameter target: credit table-like constants held in
            # TARGET/TABLE/OUTPUT-style variables (lenient by design)
            for name, values in [
                *col.scalars.items(),
                *((k, set(d.values())) for k, d in col.dicts.items()),
            ]:
                if not TARGET_VAR.search(name):
                    continue
                for v in values:
                    n = normalize_table(v)
                    if n and "/" not in v:
                        result.writes.add(n)

    for node in col.reads_raw:
        vals = col._str_values(node)
        if not vals:
            result.unresolved_reads += 1
            continue
        for v in vals:
            # ``.table(x)`` takes table names; ``.load(x)`` only counts for Tables/ paths
            if "/" in v and "Tables/" not in v:
                continue
            n = normalize_table(v)
            if n:
                result.reads.add(n)

    sql_blobs = [*col.sql_texts, *_magic_sql_cells(source)]
    for sql in sql_blobs:
        for m in SQL_PREFIXED_READ.finditer(sql):
            n = normalize_table(m.group(1))
            if n:
                result.reads.add(n)
        for m in SQL_WRITE.finditer(sql):
            n = normalize_table(m.group(1))
            if n:
                result.writes.add(n)

    # Tables written in the same notebook (temp views, CTAS) are not external reads.
    return result


def parse_notebook(rel: str) -> NotebookTables:
    return parse_notebook_source((NOTEBOOKS / rel).read_text(encoding="utf-8"))


def bronze_file_refs(rel: str) -> tuple[set[str], set[str]]:
    """Return (``Files/output`` file names, ``Files/landing`` paths) read by a bronze notebook."""
    outputs: set[str] = set()
    landing: set[str] = set()
    text = (NOTEBOOKS / rel).read_text(encoding="utf-8")
    code = "\n".join(
        line for line in text.splitlines() if not line.lstrip().startswith("#")
    )
    for kind, rest in FILES_REF.findall(code):
        if kind == "output":
            outputs.add(rest.strip("/"))
        else:
            landing.add(f"Files/landing/{rest}")
    return outputs, landing


# --------------------------------------------------------------------------
# Tests
# --------------------------------------------------------------------------


def test_use_case_table_covers_20_targets() -> None:
    assert len(USE_CASES) == 20
    assert len({uc.id for uc in USE_CASES}) == 20
    for uc in USE_CASES:
        for key in uc.keys:
            assert key in generate.DATASET_OUTPUTS, (uc.id, key)


@pytest.mark.parametrize("uc", [pytest.param(uc, id=uc.id) for uc in USE_CASES])
def test_listed_notebooks_exist(uc: UseCase) -> None:
    missing = [n for n in uc.chain if not (NOTEBOOKS / n).is_file()]
    assert not missing, f"missing notebooks: {missing}"


@pytest.mark.parametrize("uc", [pytest.param(uc, id=uc.id) for uc in USE_CASES])
def test_parser_finds_a_write_in_every_notebook(uc: UseCase) -> None:
    """Guards against a parser regression that would make the contract vacuous."""
    no_writes = [n for n in uc.chain if not parse_notebook(n).writes]
    assert not no_writes, f"parser found no table write in: {no_writes}"


@pytest.mark.parametrize("uc", _case_params())
def test_reads_are_written_upstream(uc: UseCase) -> None:
    """(a) Every table a silver/gold notebook reads is written earlier in the chain."""
    written: set[str] = set()
    problems: list[str] = []
    for rel in uc.chain:
        tables = parse_notebook(rel)
        written |= tables.writes
        if rel.startswith("bronze/"):
            continue
        missing = sorted(tables.reads - written)
        if missing:
            problems.append(f"{rel} reads never-written table(s): {missing}")
    assert not problems, "\n".join(problems)


@pytest.mark.parametrize("uc", _case_params())
def test_bronze_inputs_match_generator_outputs(uc: UseCase) -> None:
    """(b) Bronze ``Files/output`` inputs are files generate.py emits for the use case."""
    emitted = {f for key in uc.keys for f in generate.DATASET_OUTPUTS[key]}
    problems: list[str] = []
    for rel in uc.bronze:
        outputs, landing = bronze_file_refs(rel)
        for name in sorted(outputs):
            if name not in emitted:
                problems.append(
                    f"{rel}: Files/output/{name} is not emitted by keys {list(uc.keys)}"
                )
        for path in sorted(landing):
            problems.append(
                f"{rel}: non-canonical landing input {path} (no generator emits here)"
            )
    assert not problems, "\n".join(problems)


# -- parser unit tests (synthetic notebooks) -------------------------------


def test_parser_handles_common_patterns() -> None:
    src = """
TARGET = "lh_silver.silver_x"
SRC = {"a": "lh_bronze.dbo.Bronze_A"}
df = spark.table(SRC["a"])
df2 = spark.read.format("delta").load("Tables/bronze_b")
df3 = spark.sql("SELECT * FROM lh_bronze.bronze_c c JOIN lh_silver.dim_d d ON 1=1")
df.write.format("delta").mode("overwrite").saveAsTable(TARGET)
df.write.save("Tables/gold_y")
spark.sql("CREATE OR REPLACE TABLE lh_gold.gold_z AS SELECT 1")
df.createOrReplaceTempView("tmp_v")
"""
    t = parse_notebook_source(src)
    assert t.reads == {"bronze_a", "bronze_b", "bronze_c", "dim_d"}
    assert {"silver_x", "gold_y", "gold_z", "tmp_v"} <= t.writes


def test_normalize_table() -> None:
    assert normalize_table("lh_bronze.dbo.Bronze_X") == "bronze_x"
    assert (
        normalize_table("`lh_gold`.gold_x") is None
    )  # backticked layer is not normalised
    assert normalize_table("abfss://ws@onelake/lh.Lakehouse/Tables/dbo/foo") == "foo"
    assert normalize_table("Tables/foo") == "foo"
    assert normalize_table("Files/output/x.parquet") is None
