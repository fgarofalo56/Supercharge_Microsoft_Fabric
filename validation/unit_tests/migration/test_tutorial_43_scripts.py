"""Tests for the Tutorial 43 (Redshift to Fabric) companion scripts.

No vendor SDK or network: live paths run against stand-ins.
"""

import importlib.util
import json
import sys
from pathlib import Path
from types import ModuleType, SimpleNamespace
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[3]
FOLDER = ROOT / "docs/tutorials/43-redshift-to-fabric"
GUID = "11111111-2222-3333-4444-555555555555"


def _load(path: Path, name: str) -> ModuleType:
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, path)
        assert spec and spec.loader
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


# 01 and 02 use the aliases the other scripts import them under.
SCRIPTS = {
    "01_assessment.py": "redshift_t43_assessment",
    "02_schema_conversion.py": "redshift_t43_schema",
    "03_pipeline_copy.py": "redshift_t43_pipeline",
    "04_spectrum_to_shortcut.py": "redshift_t43_shortcut",
    "05_udf_conversion.py": "redshift_t43_udf",
    "06_validation_suite.py": "redshift_t43_validation",
    "07_backup_redshift_metadata.py": "redshift_t43_backup",
}
MODULES = {file: _load(FOLDER / file, name) for file, name in SCRIPTS.items()}
assess, schema, pipeline, shortcut, udf, validate, backup = MODULES.values()
checker = _load(ROOT / "scripts/check_tutorial_commands.py", "redshift_t43_checker")

from _migration_common import fabric, validation

# ------------------------------------------------------------- README commands
COMMANDS = [
    c
    for c in checker.find_commands(FOLDER / "README.md")
    if c.kind == "run" and c.script in SCRIPTS
]
ASSESSMENT = "assessment-output"
OUTPUTS = {
    ("01_assessment.py", "inventory"): [
        f"{ASSESSMENT}/{name}"
        for name in (
            "inventory.csv",
            "distkey_sortkey_report.csv",
            "spectrum_externals.csv",
            "complexity_scores.csv",
            "wlm_queues.json",
            "unsupported_features.md",
            "udfs.json",
            "query_history.csv",
        )
    ],
    ("01_assessment.py", "wave-plan"): [f"{ASSESSMENT}/migration-waves.md"],
    ("01_assessment.py", "wlm-mapping"): ["fabric-capacity-plan.md"],
    ("01_assessment.py", "capacity-recommendation"): [
        f"{ASSESSMENT}/capacity-recommendation.md"
    ],
    ("02_schema_conversion.py", ""): [
        "output-ddl/analytics.dim_player.sql",
        "output-ddl/conversion_report.md",
    ],
    ("03_pipeline_copy.py", ""): [
        "pipeline-output/pl_copy_bronze_player_session.request.json",
        "pipeline-output/pl_copy_bronze_player_session.pipeline-content.json",
    ],
    ("04_spectrum_to_shortcut.py", ""): [
        "shortcut-output/spectrum.clickstream_2026_q1.request.json",
        "shortcut-output/shortcuts.md",
    ],
    ("05_udf_conversion.py", ""): [
        f"udf-conversions/analytics.f_net.{suffix}"
        for suffix in ("original.sql", "fabric.sql", "notes.md")
    ],
    ("06_validation_suite.py", ""): ["validation-report.html"],
    ("07_backup_redshift_metadata.py", ""): [
        f"redshift-backup/{name}.json"
        for name in ("cluster", "parameters", "snapshots", "manifest")
    ],
}


def _key(command: Any) -> tuple[str, str]:
    parser = MODULES[command.script]._build_parser()
    args = parser.parse_args(list(command.args))  # AC3: parses as written
    sub = args.command if command.script == "01_assessment.py" else ""
    return command.script, sub


def test_readme_runs_every_script_and_command() -> None:
    assert {_key(c) for c in COMMANDS} == set(OUTPUTS)


@pytest.mark.parametrize("command", COMMANDS, ids=lambda c: f"{c.script}:{c.line}")
def test_readme_command_runs_in_mock_mode(
    command: Any, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    code = MODULES[command.script].main([*command.args, "--mock-mode"])
    assert code == 0
    for name in OUTPUTS[_key(command)]:
        assert (tmp_path / name).is_file(), name


@pytest.mark.parametrize("script", [s for s in SCRIPTS if not s.startswith("05")])
def test_help_says_the_live_path_is_untested(script: str) -> None:
    text = " ".join(MODULES[script]._build_parser().format_help().split())
    assert "has not been run against a real source" in text


# ----------------------------------------------------------------- 01 logic
def test_dependencies_and_wave_order() -> None:
    rows = assess.build_inventory(assess.mock_catalog())
    by_name = {r["object"]: r for r in rows}
    assert by_name["analytics.v_session_summary"]["depends_on"] == (
        "analytics.fact_player_session"
    )
    plan = assess.plan(rows, 10.0)
    where = {item: wave.number for wave in plan for item in wave.items}
    assert where["spectrum.clickstream_2026_q1"] == 1
    assert where["analytics.fact_player_session"] < where["analytics.v_session_summary"]
    assert plan[-1].label == assess.WAVE_LABELS[-1]
    readme = (FOLDER / "README.md").read_text(encoding="utf-8")
    assert readme.count("**Wave ") == len(assess.WAVE_LABELS)


def test_sizing_and_queue_mapping() -> None:
    assert assess.recommend_sku("ra3.4xlarge", 8, 120)[0] == "F128"
    assert assess.recommend_sku("ra3.4xlarge", 8, 300)[0] == "F256"
    assert "floor" in " ".join(assess.recommend_sku("dc2.large", 6, 0)[1])
    with pytest.raises(Exception, match="No sizing row"):
        assess.recommend_sku("ra3.large", 2, 0)
    assert assess.map_queue({"name": "bi_queue"})[2] == "ws-fabric-bi"
    assert assess.map_queue({"name": "mobile"})[1] == "Review"


def test_query_window_reports_the_real_span() -> None:
    assert "(5.0 days)" in assess.query_window(assess.mock_catalog()["queries"])


class FakeCursor:
    def __init__(self, log: list[str]) -> None:
        self.log = log
        self.description: list[tuple[str]] = []
        self.rows: list[tuple[Any, ...]] = []

    def execute(self, sql: str) -> None:
        self.log.append(sql)
        answers = {
            assess.SQL_TABLES: [{"schema": "s", "name": "t"}],
            assess.SQL_SIZES: [
                {
                    "schema": "s",
                    "name": "t",
                    "size_mb": 10,
                    "rows": 3,
                    "diststyle": "EVEN",
                }
            ],
            assess.SQL_COLUMNS: [
                {
                    "schema": "s",
                    "table_name": "t",
                    "name": "amount",
                    "data_type": "numeric",
                    "length": None,
                    "precision": 12,
                    "scale": 2,
                    "is_nullable": "NO",
                    "column_default": None,
                }
            ],
            assess.SQL_TABLE_DEF: [
                {
                    "schema": "s",
                    "table_name": "t",
                    "name": "amount",
                    "encoding": "az64",
                    "distkey": True,
                    "sortkey": -1,
                }
            ],
        }
        rows = answers.get(sql, [])
        self.description = [(k,) for k in rows[0]] if rows else []
        self.rows = [tuple(r.values()) for r in rows]

    def fetchall(self) -> list[tuple[Any, ...]]:
        return self.rows

    def close(self) -> None:
        pass


def test_collect_catalog_from_a_stand_in_connection() -> None:
    log: list[str] = []
    connection = SimpleNamespace(cursor=lambda: FakeCursor(log))
    catalog = assess.collect_catalog(connection)
    [table] = catalog["tables"]
    assert table["columns"][0]["type"] == "numeric(12,2)"
    assert table["columns"][0]["sortkey"] == -1 and table["rows"] == 3
    assert 'SET search_path TO "s"' in log


def test_connect_takes_the_password_from_env_or_iam(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seen: list[dict[str, Any]] = []
    psycopg2 = SimpleNamespace(
        connect=lambda **kw: seen.append(kw) or SimpleNamespace()
    )
    credentials = {"DbUser": "IAM:me", "DbPassword": "temporary"}
    boto3 = SimpleNamespace(
        client=lambda *a, **k: SimpleNamespace(
            get_cluster_credentials=lambda **kw: credentials
        )
    )
    monkeypatch.setitem(sys.modules, "psycopg2", psycopg2)
    monkeypatch.setitem(sys.modules, "boto3", boto3)
    monkeypatch.setenv("RS_PW", "from-env")
    assess.connect("c.example.com", "db", "me", password_env="RS_PW")
    assess.connect("c.example.com", "db", "me", password_env="RS_PW", iam=True)
    assert [s["password"] for s in seen] == ["from-env", "temporary"]
    assert seen[1]["user"] == "IAM:me"


# ----------------------------------------------------------------- 02 logic
def _column(kind: str, **extra: Any) -> dict[str, Any]:
    return {"name": "c", "type": kind, "nullable": False, "default": None, **extra}


def test_identity_integer_becomes_bigint_identity() -> None:
    line, notes = schema.convert_column(
        _column("INTEGER", default="\"identity\"(1, 0, '1,1'::text)")
    )
    assert line == "[c] BIGINT IDENTITY NOT NULL"
    assert "gaps" in notes[0]


@pytest.mark.parametrize(
    ("source", "target"),
    [
        ("TIMESTAMPTZ", "datetime2(6)"),
        ("timestamp with time zone", "datetime2(6)"),
        ("character varying(120)", "varchar(120)"),
        ("character varying(65535)", "varchar(max)"),
        ("numeric(18,4)", "decimal(18,4)"),
        ("super", "varchar(max)"),
        ("hllsketch", None),
        ("geometry", None),
    ],
)
def test_type_mapping(source: str, target: str | None) -> None:
    assert schema.convert_type(source)[0] == target


def test_no_redshift_physical_clause_survives(tmp_path: Path) -> None:
    schema.convert(assess.mock_catalog(), tmp_path, include_views=True, target="x")
    for path in tmp_path.glob("*.sql"):
        lines = path.read_text(encoding="utf-8").splitlines()
        code = "\n".join(x for x in lines if not x.startswith("--")).upper()
        for word in ("DISTKEY", "SORTKEY", "DISTSTYLE", "ENCODE", "DATETIMEOFFSET"):
            assert word not in code, (path.name, word)


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("SELECT DATEADD('day', 7, d) FROM t", "SELECT DATEADD(day, 7, d) FROM t"),
        ("SELECT a FROM t LIMIT 5", "SELECT TOP (5) a FROM t"),
        ("SELECT x::INT FROM t", "SELECT CAST(x AS int) FROM t"),
        ("SELECT STRPOS(s, 'a')", "SELECT CHARINDEX('a', s)"),
        ("SELECT POSITION('a' IN s)", "SELECT CHARINDEX('a', s)"),
        ("SELECT LISTAGG(n, ',') FROM t", "SELECT STRING_AGG(n, ',') FROM t"),
        (
            "SELECT APPROXIMATE COUNT(DISTINCT id) FROM t",
            "SELECT APPROX_COUNT_DISTINCT(id) FROM t",
        ),
        (
            "SELECT MEDIAN(COALESCE(a, 0)) FROM t",
            "SELECT PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY COALESCE(a, 0)) FROM t",
        ),
        (
            "SELECT 'MEDIAN(x) LIMIT 1' AS s, TRUE",
            "SELECT 'MEDIAN(x) LIMIT 1' AS s, 1",
        ),
    ],
)
def test_dialect_rules(source: str, expected: str) -> None:
    result = schema.translate_sql(source)
    assert result.sql == expected and not result.review


@pytest.mark.parametrize(
    "source",
    [
        "SELECT a FROM t WHERE a ~ '^x'",
        "SELECT a || b FROM t",
        "SELECT * FROM (SELECT a FROM t LIMIT 3) s",
        "SELECT (a + b)::int FROM t",
        "SELECT weird_fn(a) FROM t",
        "SELECT REGEXP_SUBSTR(a, 'x') FROM t",
        "SELECT DECODE(a, 1, 'x') FROM t",
    ],
)
def test_unsettled_dialect_is_marked_for_review(source: str) -> None:
    assert schema.translate_sql(source).review


def test_nvl_becomes_coalesce_and_known_calls_need_no_review() -> None:
    result = schema.translate_sql(
        "SELECT NVL(a, 'weird_fn(x)'), a::decimal(18,2), SUM(b) OVER (PARTITION BY c) "
        "FROM t WHERE c IN (1, 2) AND (d > 1)"
    )
    assert "COALESCE(a, 'weird_fn(x)')" in result.sql
    assert result.review == []


def test_live_conversion_uses_the_assessment_reader(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(assess, "connect", lambda *a, **k: "conn")
    monkeypatch.setattr(assess, "collect_catalog", lambda c: assess.mock_catalog())
    argv = ["--source-host", "h", "--source-db", "d", "--source-user", "u"]
    assert schema.main([*argv, "--output-ddl", str(tmp_path)]) == 0
    assert (tmp_path / "analytics.agg_daily_revenue.sql").is_file()


# ------------------------------------------------------------- 03 and 04
class FakeClient:
    posted: list[tuple[str, dict]] = []

    def post(self, url: str, body: dict) -> dict:
        self.posted.append((url, body))
        return {}


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> list[tuple[str, dict]]:
    FakeClient.posted = []
    monkeypatch.setattr(fabric, "FabricClient", FakeClient)
    return FakeClient.posted


def test_pipeline_is_sent_only_with_apply(
    tmp_path: Path, client: list[tuple[str, dict]]
) -> None:
    argv = ["--source-s3", "s3://bucket-a/x/y/", "--target-lakehouse", "lh"]
    argv += ["--target-table", "t1", "--workspace-id", GUID, "--copy-mode", "delta"]
    argv += ["--lakehouse-id", GUID, "--s3-connection-id", GUID]
    argv += ["--output-dir", str(tmp_path)]
    assert pipeline.main(argv) == 0 and not client
    assert pipeline.main([*argv, "--apply"]) == 0
    assert client[0][0].endswith(f"workspaces/{GUID}/dataPipelines")
    content = json.loads((tmp_path / "pl_copy_t1.pipeline-content.json").read_text())
    copy = content["properties"]["activities"][0]["typeProperties"]
    assert copy["source"]["storeSettings"]["wildcardFolderPath"] == "x/y"
    assert copy["sink"]["tableActionOption"] == "Append"


def test_shortcut_body_and_apply(
    tmp_path: Path, client: list[tuple[str, dict]]
) -> None:
    row = shortcut.MOCK_ROWS[0]
    body = shortcut.shortcut_body(row, "us-east-1", GUID)
    assert body["path"] == "Files/spectrum/spectrum"
    assert body["target"]["amazonS3"]["subpath"] == "/spectrum/clickstream/2026q1"
    with pytest.raises(ValueError):
        shortcut.shortcut_body({**row, "name": "../x"}, "us-east-1", GUID)
    listing = tmp_path / "externals.csv"
    listing.write_text(
        "schema,name,location,input_format\n"
        "s,t,s3://bucket-a/p,parquet\ns,bad,hdfs://x,parquet\n",
        encoding="utf-8",
    )
    argv = ["--spectrum-inventory", str(listing), "--workspace-id", GUID]
    argv += ["--lakehouse-id", GUID, "--s3-connection-id", GUID]
    argv += ["--aws-region", "us-east-1", "--output-dir", str(tmp_path), "--apply"]
    assert shortcut.main(argv) == 0
    assert [b["name"] for _, b in client] == ["t"]
    assert "skipped" in (tmp_path / "shortcuts.md").read_text(encoding="utf-8")


# ----------------------------------------------------------------- 05 logic
def test_udf_drafts(tmp_path: Path) -> None:
    sql, python_udf, procedure = assess.mock_catalog()["routines"]
    draft, review = udf.convert_routine(sql)
    assert "RETURN @p1 - @p2;" in draft and review
    draft, review = udf.convert_routine(python_udf)
    assert draft.startswith("-- No T-SQL") and "2026-06-30" in review[0]
    draft, _ = udf.convert_routine(procedure)
    assert "PRINT 'refreshed';" in draft and "@p1 date" in draft
    listing = tmp_path / "udfs.json"
    listing.write_text(json.dumps([sql, sql]), encoding="utf-8")
    assert udf.main(["--udfs", str(listing), "--output-dir", str(tmp_path)]) == 0
    assert (tmp_path / "analytics.f_net_2.fabric.sql").is_file()


# ----------------------------------------------------------------- 06 live
def test_validation_live_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    specs = validation.mock_tables()
    source, target = validation.mock_readers(specs)
    monkeypatch.setattr(assess, "connect", lambda *a, **k: "conn")
    monkeypatch.setattr(validation, "load_tables", lambda path: specs)
    monkeypatch.setattr(validation, "DbApiReader", lambda conn, style: source)
    monkeypatch.setattr(
        validation,
        "FabricWarehouseReader",
        SimpleNamespace(from_ids=lambda ws, wh: target),
    )
    argv = ["--redshift-host", "h", "--redshift-db", "d", "--redshift-user", "u"]
    argv += ["--target-workspace", GUID, "--target-warehouse", GUID]
    argv += ["--tables-yaml", "t.yaml", "--output-report", str(tmp_path / "r.html")]
    assert validate.main(argv) == 0
    target.tables["dbo.sales"].pop()
    assert validate.main(argv) == 3


# ----------------------------------------------------------------- 07 live
def test_backup_live_path_redacts_secrets(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    pages = {
        "describe_clusters": {
            "Clusters": [
                {
                    "ClusterIdentifier": "c",
                    "ClusterParameterGroups": [{"ParameterGroupName": "g"}],
                    "PendingModifiedValues": {"MasterUserPassword": "hunter2"},
                    "MasterPasswordSecretArn": "arn:aws:secretsmanager:x",
                }
            ]
        },
        "describe_cluster_parameters": {"Parameters": []},
        "describe_cluster_snapshots": {"Snapshots": [{"SnapshotIdentifier": "s"}]},
    }
    fake = SimpleNamespace(
        get_paginator=lambda op: SimpleNamespace(paginate=lambda **kw: [pages[op]])
    )
    monkeypatch.setitem(
        sys.modules, "boto3", SimpleNamespace(client=lambda *a, **k: fake)
    )
    assert backup.main(["--cluster", "c", "--output", str(tmp_path)]) == 0
    saved = (tmp_path / "cluster.json").read_text(encoding="utf-8")
    assert "hunter2" not in saved and "arn:aws:secretsmanager:x" in saved
    manifest = json.loads((tmp_path / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["snapshots"] == 1
