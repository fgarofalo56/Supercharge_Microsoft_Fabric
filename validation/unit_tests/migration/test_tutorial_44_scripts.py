"""Tutorial 44 (BigQuery to Fabric) companion scripts.

No network, credentials or vendor SDK: live paths run against stand-ins.
"""

from __future__ import annotations

import importlib.util
import json
import re
import sys
import types
from datetime import datetime, timezone
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[3]
TUTORIAL = ROOT / "docs" / "tutorials" / "44-bigquery-to-fabric"
README = TUTORIAL / "README.md"


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module  # dataclasses need the module registered
    spec.loader.exec_module(module)
    return module


def _script(stem: str):
    return _load(f"tut44_{stem}", TUTORIAL / f"{stem}.py")


assess = _script("01_assessment")
translator = _script("02_sql_translator")
export = _script("03_export_to_gcs")
dags = _script("04_dataflow_to_fabric")
suite = _script("05_validation_suite")
backup = _script("07_backup_bq_metadata")
checker = _load("tut44_checker", ROOT / "scripts" / "check_tutorial_commands.py")
MODULES = {
    m.__name__.removeprefix("tut44_"): m
    for m in (assess, translator, export, dags, suite, backup)
}

COMMANDS = [
    c
    for c in checker.find_commands(README)
    if c.kind == "run" and c.script[:2].isdigit()
]


# ---------------------------------------------------------------- README runs
def _expected(stem: str, args: tuple[str, ...]) -> list[str]:
    command = args[args.index("--command") + 1] if "--command" in args else ""
    if stem == "01_assessment":
        return {
            "": [
                f"assessment-output/{name}"
                for name in (
                    "inventory.csv",
                    "slot_consumption.csv",
                    "complexity_scores.csv",
                    "udfs.json",
                    "unsupported_features.md",
                    "in-scope-tables.yaml",
                )
            ],
            "wave-plan": ["assessment-output/migration-waves.md"],
            "capacity-recommendation": ["assessment-output/capacity-recommendation.md"],
            "egress-estimate": [],
        }[command]
    return {
        "02_sql_translator": ["fabric-tsql/daily_sales.sql"],
        "03_export_to_gcs": ["export-sql/export-data.sql"],
        "04_dataflow_to_fabric": [
            "fabric-pipelines/daily_sales.request.json",
            "fabric-pipelines/conversion-report.md",
        ],
        "05_validation_suite": ["validation-report.html"],
        "07_backup_bq_metadata": ["bq-backup/manifest.json"],
    }[stem]


def test_readme_runs_every_script_and_no_removed_one():
    assert {Path(c.script).stem for c in COMMANDS} == set(MODULES)
    assert len(COMMANDS) == 9


@pytest.mark.parametrize("command", COMMANDS, ids=lambda c: f"{c.script}:{c.line}")
def test_readme_command_parses_and_runs_in_mock_mode(command, tmp_path, monkeypatch):
    stem = Path(command.script).stem
    module = MODULES[stem]
    module._build_parser().parse_args(list(command.args))  # as written
    monkeypatch.chdir(tmp_path)
    assert module.main([*command.args, "--mock-mode"]) == 0
    for name in _expected(stem, command.args):
        assert (tmp_path / name).is_file(), name


def test_live_path_is_labelled_in_help():
    for stem, module in MODULES.items():
        labelled = "has not been run" in module._build_parser().description
        assert labelled is (stem != "02_sql_translator"), stem


# ----------------------------------------------------------------- translator
RULES = [
    ("CAST(x AS INT64)", "CAST(x AS BIGINT)"),
    ("SAFE_CAST(x AS INT64)", "TRY_CAST(x AS BIGINT)"),
    ("CAST(x AS FLOAT64)", "CAST(x AS FLOAT)"),
    ("CAST(x AS NUMERIC)", "CAST(x AS DECIMAL(38,9))"),
    ("CAST(x AS NUMERIC(10, 2))", "CAST(x AS DECIMAL(10,2))"),
    ("CAST(x AS STRING)", "CAST(x AS VARCHAR(MAX))"),
    ("CAST(x AS BYTES)", "CAST(x AS VARBINARY(MAX))"),
    ("CAST(x AS BOOL)", "CAST(x AS BIT)"),
    ("CAST(x AS TIMESTAMP)", "CAST(x AS DATETIME2(6))"),
    ("PARSE_DATE('%Y-%m-%d', s)", "CONVERT(DATE, s, 23)"),
    ("PARSE_TIMESTAMP('%Y-%m-%d %H:%M:%S', s)", "TRY_CAST(s AS DATETIME2(6))"),
    ("FORMAT_DATE('%Y-%m', d)", "FORMAT(d, 'yyyy-MM')"),
    ("FORMAT_TIMESTAMP('%Y-%m-%d %H:%M:%S', t)", "FORMAT(t, 'yyyy-MM-dd HH:mm:ss')"),
    ("CURRENT_DATE()", "CAST(SYSUTCDATETIME() AS DATE)"),
    ("CURRENT_TIMESTAMP()", "SYSUTCDATETIME()"),
    ("DATE_ADD(d, INTERVAL 7 DAY)", "DATEADD(DAY, 7, d)"),
    ("DATE_DIFF(d1, d2, DAY)", "DATEDIFF(DAY, d2, d1)"),
    ("DATE_TRUNC(d, MONTH)", "DATETRUNC(MONTH, d)"),
    ("TIMESTAMP_TRUNC(t, HOUR)", "DATETRUNC(HOUR, t)"),
    ("LAST_DAY(d, MONTH)", "EOMONTH(d)"),
    ("UNIX_SECONDS(t)", "DATEDIFF_BIG(SECOND, '1970-01-01', t)"),
    ("CONCAT(a, b, c)", "CONCAT(a, b, c)"),
    ("STRING_AGG(x, ',')", "STRING_AGG(x, ',')"),
    ("LOWER(s), UPPER(s), TRIM(s)", "LOWER(s), UPPER(s), TRIM(s)"),
    ("WHERE REGEXP_CONTAINS(s, r'^abc')", "WHERE s LIKE 'abc%'"),
    ("WHERE STARTS_WITH(s, 'foo')", "WHERE s LIKE 'foo%'"),
    ("WHERE ENDS_WITH(s, 'bar')", "WHERE s LIKE '%bar'"),
    ("IF(c, a, b)", "IIF(c, a, b)"),
    ("IFNULL(x, y)", "COALESCE(x, y)"),
    ("NULLIF(x, y), COALESCE(x, y)", "NULLIF(x, y), COALESCE(x, y)"),
    ("MOD(x, y)", "((x) % (y))"),
    ("APPROX_COUNT_DISTINCT(x)", "APPROX_COUNT_DISTINCT(x)"),
    ("ANY_VALUE(x)", "MIN(x)"),
    ("COUNTIF(a > 1)", "SUM(CASE WHEN a > 1 THEN 1 ELSE 0 END)"),
    (
        "SUM(x) OVER (PARTITION BY a ORDER BY b ROWS BETWEEN 1 PRECEDING AND CURRENT ROW)",
        "SUM(x) OVER (PARTITION BY a ORDER BY b ROWS BETWEEN 1 PRECEDING AND CURRENT ROW)",
    ),
    ("LAG(x, 1, 0) OVER (ORDER BY y)", "LAG(x, 1, 0) OVER (ORDER BY y)"),
    ("LEAD(x, 1, 0) OVER (ORDER BY y)", "LEAD(x, 1, 0) OVER (ORDER BY y)"),
    (
        "QUALIFY ROW_NUMBER() OVER (ORDER BY ts) = 1",
        "QUALIFY ROW_NUMBER() OVER (ORDER BY ts) = 1",
    ),
    # nested calls, with the flipped arguments inside
    (
        "IFNULL(DATE_DIFF(CURRENT_DATE(), CAST(d AS DATE), DAY), 0)",
        "COALESCE(DATEDIFF(DAY, CAST(d AS DATE), CAST(SYSUTCDATETIME() AS DATE)), 0)",
    ),
    # strings, comments and quoted names stay as they are
    ("SELECT 'DATE_DIFF(a, b, DAY)'", "SELECT 'DATE_DIFF(a, b, DAY)'"),
    ("-- IFNULL(a, b)\nSELECT 1", "-- IFNULL(a, b)\nSELECT 1"),
    ("SELECT `IFNULL(a)` FROM `ds.t`", "SELECT [IFNULL(a)] FROM [ds].[t]"),
    ('SELECT "it is"', "SELECT 'it is'"),
    ("INSERT INTO ds.t (a, b) VALUES (1, 2)", "INSERT INTO ds.t (a, b) VALUES (1, 2)"),
    (
        "CREATE TABLE ds.t (id INT64, name STRING, at TIMESTAMP)",
        "CREATE TABLE ds.t (id BIGINT, name VARCHAR(MAX), at DATETIME2(6))",
    ),
]


@pytest.mark.parametrize(("source", "expected"), RULES)
def test_rule_translates_without_review(source, expected):
    result, findings = translator.translate(source)
    assert result == expected
    assert findings == []


REVIEWED = [
    ("CAST(x AS BIGNUMERIC)", "CAST(x AS DECIMAL(38,9))"),
    ("PARSE_DATE('%d/%m/%Y', s)", "TRY_PARSE(s AS DATE USING 'en-US')"),
    ("EXTRACT(DAYOFWEEK FROM d)", "DATEPART(WEEKDAY, d)"),
    ("DATE_TRUNC(d, WEEK)", "DATETRUNC(WEEK, d)"),
    (
        "ARRAY_TO_STRING(arr, ',')",
        "(SELECT STRING_AGG(value, ',') FROM OPENJSON(arr))",
    ),
    ("SPLIT(s, ',')", "STRING_SPLIT(s, ',')"),
    ("REGEXP_CONTAINS(s, r'a.c')", "REGEXP_CONTAINS(s, 'a.c')"),
    (r"REGEXP_EXTRACT(s, r'(\d+)')", r"REGEXP_EXTRACT(s, '(\d+)')"),
    (r"REGEXP_REPLACE(s, r'\d+', 'X')", r"REGEXP_REPLACE(s, '\d+', 'X')"),
    ("LENGTH(s)", "LEN(s)"),
    ("LPAD(s, 10, '0')", "RIGHT(REPLICATE('0', 10) + s, 10)"),
    (
        "SELECT STARTS_WITH(s, 'a')",
        "SELECT s LIKE 'a%'",
    ),
    ("APPROX_QUANTILES(x, 100)", "APPROX_QUANTILES(x, 100)"),
    ("STRUCT(a, b, c)", "STRUCT(a, b, c)"),
    ("CAST(x AS ARRAY<INT64>)", "CAST(x AS ARRAY<INT64>)"),
    ("FROM o, UNNEST(o.items) AS i", "FROM o CROSS APPLY OPENJSON(o.items)"),
    ("FROM o CROSS JOIN UNNEST(o.items) AS i", "FROM o CROSS APPLY OPENJSON("),
    ("RANGE BETWEEN INTERVAL 7 DAY PRECEDING AND CURRENT ROW", "INTERVAL"),
    ("GENERATE_UUID()", "GENERATE_UUID()"),
    ("analytics.fmt_phone(p)", "analytics.fmt_phone"),
    ("NET.HOST(url)", "NET.HOST"),
    ("SELECT * EXCEPT (a) FROM t", "EXCEPT"),
    ("SELECT a FROM t LIMIT 5", "LIMIT"),
    ("SELECT a / b", "a /"),
    ("SELECT a || b", "||"),
    ("SELECT 'it\\'s'", "'it\\'s'"),
]


@pytest.mark.parametrize(("source", "expected"), REVIEWED)
def test_anything_outside_the_rules_is_marked(source, expected):
    result, findings = translator.translate(source)
    assert expected in _without_markers(result)
    assert findings
    assert "/* REVIEW: " in result


def _without_markers(sql: str) -> str:
    return re.sub(r" /\* REVIEW: .*?\*/", "", sql)


def test_safe_divide_avoids_integer_division():
    result, _ = translator.translate("SAFE_DIVIDE(a, b)")
    assert _without_markers(result) == (
        "CASE WHEN (b) = 0 THEN NULL ELSE CAST(a AS FLOAT) / (b) END"
    )


def test_line_comment_inside_arguments_cannot_swallow_code():
    result, _ = translator.translate("IFNULL(a, -- note\n b)")
    assert result == "COALESCE(a, /* note */\n b)"


def test_translator_reads_a_folder(tmp_path):
    (tmp_path / "in" / "sub").mkdir(parents=True)
    (tmp_path / "in" / "sub" / "q.sql").write_text("SELECT IFNULL(a, 0)", "utf-8")
    args = [
        "--source-sql-folder",
        str(tmp_path / "in"),
        "--output-tsql-folder",
        str(tmp_path / "out"),
    ]
    assert translator.main(args) == 0
    assert (tmp_path / "out" / "sub" / "q.sql").read_text("utf-8") == (
        "SELECT COALESCE(a, 0)"
    )


# ----------------------------------------------------------------- assessment
def test_egress_is_computed_from_its_inputs():
    assert assess.budget_with_buffer(2210) == pytest.approx(2652)
    rows = assess.inventory_rows(assess.mock_snapshot())
    estimate = assess.egress_estimate(rows, "compressed-parquet")
    assert estimate["logical_tb"] == pytest.approx(18.4, abs=1e-3)
    assert round(estimate["low"]) == 1782
    assert round(estimate["high"]) == 2208
    assert estimate["budget"] == pytest.approx(estimate["high"] * 1.2)


def test_complexity_capacity_and_wave_order():
    plain = assess.Table("us", "p", "d", "t")
    nested = assess.Table("us", "p", "d", "t", data_types=["ARRAY<STRUCT<a INT64>>"])
    assert assess.complexity_score(plain) == 0
    assert assess.complexity_score(nested) == 50
    history = [{"day": "2026-04-01", "slot_hours": "2400"}]  # 100 slots
    assert assess.recommend_capacity(history, 2000, 0.65)[0] == "F64"
    assert assess.recommend_capacity(history, 0, 0.65)[0] == "F32"
    assert assess.wave_stage("warehouse", "dim_date", 500) == 0
    assert assess.wave_stage("gold", "fact_sales", 500) == 3


# ------------------------------------------------------------------ live paths
class _Row(dict):
    pass


class _Client:
    """Stand-in for ``bigquery.Client``."""

    def __init__(self, answer, log):
        self.answer, self.log = answer, log

    def __call__(self, project):
        return self

    def query(self, sql, location=None):
        self.log.append((sql, location))
        rows = [_Row(r) for r in self.answer(sql)]
        return types.SimpleNamespace(result=lambda: rows)


def _fake_bigquery(monkeypatch, answer=lambda sql: []):
    log: list = []
    module = types.ModuleType("google.cloud.bigquery")
    module.Client = _Client(answer, log)
    monkeypatch.setitem(sys.modules, "google.cloud.bigquery", module)
    return log


def _bigquery_answers(sql: str) -> list[dict]:
    table = {"table_schema": "bronze", "table_name": "events"}
    if "INFORMATION_SCHEMA.TABLE_STORAGE" in sql:
        return [
            {
                **table,
                "total_rows": 5,
                "total_logical_bytes": 2 * assess.GB,
                "storage_last_modified_time": datetime(2026, 1, 1, tzinfo=timezone.utc),
            }
        ]
    if "INFORMATION_SCHEMA.TABLES" in sql:
        return [{**table, "table_type": "BASE TABLE"}]
    if "INFORMATION_SCHEMA.COLUMNS" in sql:
        return [
            {
                **table,
                "column_name": "d",
                "data_type": "DATE",
                "is_partitioning_column": "YES",
                "clustering_ordinal_position": None,
            }
        ]
    if "INFORMATION_SCHEMA.PARTITIONS" in sql:
        return [{"table_name": "events", "partition_id": "20260401"}]
    return []


def test_assessment_live_path(tmp_path, monkeypatch):
    log = _fake_bigquery(monkeypatch, _bigquery_answers)
    args = ["--gcp-project", "my-proj", "--regions", "US,EU"]
    assert assess.main([*args, "--output-dir", str(tmp_path)]) == 0
    assert {location for _, location in log} == {"us", "eu"}
    assert any(
        "`my-proj`.`region-eu`.INFORMATION_SCHEMA.TABLE_STORAGE" in s for s, _ in log
    )
    scope = yaml.safe_load((tmp_path / "in-scope-tables.yaml").read_text("utf-8"))
    assert scope["tables"][0]["partitions"] == ["20260401"]
    assert "2.0" in (tmp_path / "inventory.csv").read_text("utf-8")


def test_assessment_refuses_a_project_id_that_could_break_the_query(monkeypatch):
    log = _fake_bigquery(monkeypatch)
    assert assess.main(["--gcp-project", "p`; DROP TABLE x"]) == 1
    assert log == []


def test_partition_filters():
    label, where = export.partition_filter("d", "DATE", "20260401")
    assert label == "2026-04-01"
    assert where == "`d` >= DATE '2026-04-01' AND `d` < DATE '2026-04-02'"
    assert export.partition_filter("x", "INGESTION", "202612")[1].endswith(
        "`_PARTITIONTIME` < TIMESTAMP '2027-01-01 00:00:00'"
    )
    assert export.partition_filter("d", "DATE", "__NULL__")[1] == "`d` IS NULL"
    assert export.partition_filter("n", "INT64", "100") is None


def test_export_refuses_unsafe_names():
    with pytest.raises(export.cli.CliError):
        export.plan_exports("my-proj", "bucket", [{"dataset": "a`", "table": "t"}])
    with pytest.raises(export.cli.CliError):
        export.plan_exports("my-proj", "b'ucket", [])


@pytest.mark.parametrize("apply", [False, True])
def test_export_runs_only_with_apply(apply, tmp_path, monkeypatch):
    log = _fake_bigquery(monkeypatch)
    tables = tmp_path / "t.yaml"
    tables.write_text("tables:\n- {dataset: d, table: t, region: eu}\n", "utf-8")
    args = ["--gcp-project", "my-proj", "--bucket", "my-bucket"]
    args += ["--tables-yaml", str(tables), "--output-dir", str(tmp_path)]
    assert export.main(args + (["--apply"] if apply else [])) == 0
    sql = (tmp_path / "export-data.sql").read_text("utf-8")
    assert "gs://my-bucket/d/t/part-*.parquet" in sql
    assert [location for _, location in log] == (["eu"] if apply else [])


def test_dag_is_parsed_not_imported():
    source = """
import not_installed
raise SystemExit("imported")
with DAG("etl", schedule_interval="@hourly"):
    a = PythonOperator(task_id="a")
    b = BigQueryInsertJobOperator(task_id="b")
    c = EmptyOperator(task_id="c")
    d = DummyOperator(task_id="d")
    a >> [b, c] >> d
    d.set_downstream(missing)
"""
    dag = dags.parse_dag(source, "x.py")
    assert (dag.dag_id, dag.schedule) == ("etl", "@hourly")
    assert dag.tasks["b"].upstream == ["a"]
    assert dag.tasks["d"].upstream == ["b", "c"]
    assert any("missing" in note for note in dag.notes)
    activities = dags.to_pipeline(dag)["properties"]["activities"]
    assert [a["type"] for a in activities] == ["Fail", "Fail", "Wait", "Wait"]


@pytest.mark.parametrize("apply", [False, True])
def test_pipeline_is_created_only_with_apply(apply, tmp_path, monkeypatch):
    posted = []
    client = types.SimpleNamespace(post=lambda url, body: posted.append(url))
    monkeypatch.setattr(dags.fabric, "FabricClient", lambda: client)
    (tmp_path / "dags").mkdir()
    (tmp_path / "dags" / "d.py").write_text(dags.MOCK_DAG, "utf-8")
    args = ["--source-dag-folder", str(tmp_path / "dags")]
    args += ["--target-workspace", "11111111-2222-3333-4444-555555555555"]
    args += ["--output-dir", str(tmp_path / "out")]
    assert dags.main(args + (["--apply"] if apply else [])) == 0
    assert len(posted) == int(apply)
    assert (tmp_path / "out" / "daily_sales.request.json").is_file()


def test_validation_live_path_reads_both_sides(tmp_path, monkeypatch):
    queries = []

    class Cursor:
        def execute(self, sql):
            queries.append(sql)
            counting = sql.startswith("SELECT COUNT(*)")
            self.description = [("n",)] if counting else [("id",)]
            self.rows = [(2,)] if counting else [(1,), (2,)]

        def fetchall(self):
            return self.rows

        def close(self):
            pass

    _fake_bigquery(monkeypatch)
    dbapi = types.ModuleType("google.cloud.bigquery.dbapi")
    dbapi.connect = lambda client: types.SimpleNamespace(cursor=Cursor)
    monkeypatch.setitem(sys.modules, "google.cloud.bigquery.dbapi", dbapi)
    target = suite.validation.MockReader({"dbo.t": [{"id": 1}, {"id": 2}]})
    monkeypatch.setattr(
        suite.validation.FabricWarehouseReader, "from_ids", lambda *a: target
    )
    tables = tmp_path / "tables.yaml"
    tables.write_text("tables:\n- {source: d.t, target: dbo.t, key: [id]}\n", "utf-8")
    args = ["--source-bq-project", "my-proj", "--target-workspace", "w"]
    args += ["--target-warehouse", "h", "--tables-yaml", str(tables)]
    args += ["--output-report", str(tmp_path / "r.html")]
    assert suite.main(args) == 0
    assert "SELECT COUNT(*) FROM `d`.`t`" in queries
    target.tables["dbo.t"].pop()
    assert suite.main(args) == 3


def test_backup_live_path_writes_counts(tmp_path, monkeypatch):
    log = _fake_bigquery(
        monkeypatch, lambda sql: [{"ddl": "x"}] if sql.endswith(".TABLES") else []
    )
    assert backup.main(["--project", "my-proj", "--output", str(tmp_path)]) == 0
    manifest = json.loads((tmp_path / "manifest.json").read_text("utf-8"))
    assert manifest["files"]["us/tables.json"] == 1
    assert len(log) == len(backup.VIEWS)


def test_missing_sdk_is_a_clear_error(monkeypatch, caplog):
    monkeypatch.setitem(sys.modules, "google.cloud.bigquery", None)
    assert backup.main(["--project", "my-proj"]) == 1
    assert "google-cloud-bigquery" in caplog.text
