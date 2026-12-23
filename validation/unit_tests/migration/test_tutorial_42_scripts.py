"""Tests for the Tutorial 42 (Databricks to Fabric) companion scripts.

No network or vendor SDK: live paths run against stand-ins.
"""

from __future__ import annotations

import base64
import importlib.util
import json
import socket
import sys
from pathlib import Path
from types import ModuleType, SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[3]
FOLDER = ROOT / "docs" / "tutorials" / "42-databricks-to-fabric"
GUID = "11111111-2222-3333-4444-555555555555"


def _load(path: Path, name: str):
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


def _script(filename: str):
    # "t42_assessment" is the name the sibling loader in the scripts uses.
    return _load(FOLDER / filename, "t42_" + filename[3:-3])


assessment = _script("01_assessment.py")
notebooks = _script("02_notebook_migration.py")
workflows = _script("03_workflow_migration.py")
ddl = _script("04_dbsql_ddl_conversion.py")
catalog = _script("05_unity_catalog_export.py")
suite = _script("06_validation_suite.py")
backup = _script("07_backup_databricks_metadata.py")
checker = _load(ROOT / "scripts" / "check_tutorial_commands.py", "t42_checker")

SCRIPTS = {
    "01_assessment.py": assessment,
    "02_notebook_migration.py": notebooks,
    "03_workflow_migration.py": workflows,
    "04_dbsql_ddl_conversion.py": ddl,
    "05_unity_catalog_export.py": catalog,
    "06_validation_suite.py": suite,
    "07_backup_databricks_metadata.py": backup,
}


# ----------------------------------------------------- README commands (AC3, 4)
COMMANDS = [
    c
    for c in checker.find_commands(FOLDER / "README.md")
    if c.kind == "run" and c.script.endswith(".py")
]
NEW_COMMANDS = [c for c in COMMANDS if c.script in SCRIPTS]


def _outputs(command) -> list[str]:
    args = command.args
    if command.script == "01_assessment.py":
        if "wave-plan" in args:
            return ["assessment-output/migration-waves.md"]
        if "capacity-recommendation" in args:
            return ["assessment-output/capacity-recommendation.md"]
        names = [*assessment.INVENTORY_FILES, "complexity_scores.csv"]
        return [f"assessment-output/{n}" for n in [*names, "unsupported_features.md"]]
    return {
        "02_notebook_migration.py": ["fabric-notebooks/manual-review.md"],
        "03_workflow_migration.py": [
            "fabric-pipelines/nightly_etl.pipeline.json",
            "fabric-pipelines/nightly_etl.request.json",
            "fabric-pipelines/manual-review.md",
        ],
        "04_dbsql_ddl_conversion.py": [
            "output-ddl/main.gold.fact_slot_revenue.sql",
            "output-ddl/manual-review.md",
        ],
        "05_unity_catalog_export.py": [f"uc-export/{n}.json" for n in catalog.FILES],
        "06_validation_suite.py": ["validation-report.html"],
        "07_backup_databricks_metadata.py": ["databricks-backup/manifest.json"],
    }[command.script]


def test_readme_runs_every_new_script():
    assert {c.script for c in NEW_COMMANDS} == set(SCRIPTS)


@pytest.mark.parametrize("command", COMMANDS, ids=lambda c: f"{c.script}:{c.line}")
def test_readme_command_parses(command):
    module = SCRIPTS.get(command.script)
    if module is None:
        module = _load(FOLDER / command.script, "t42_delta")
    module._build_parser().parse_args(list(command.args))


@pytest.mark.parametrize("command", NEW_COMMANDS, ids=lambda c: f"{c.script}:{c.line}")
def test_readme_command_runs_in_mock_mode(command, tmp_path, monkeypatch):
    def refuse(*args, **kwargs):
        raise AssertionError("mock mode opened a connection")

    monkeypatch.setattr(socket.socket, "connect", refuse)
    for module in ("databricks", "databricks.sdk", "mlflow", "pyodbc", "azure"):
        monkeypatch.setitem(sys.modules, module, None)
    monkeypatch.chdir(tmp_path)

    code = SCRIPTS[command.script].main([*command.args, "--mock-mode"])

    assert code == 0
    for name in _outputs(command):
        assert (tmp_path / name).is_file(), name


@pytest.mark.parametrize("module", SCRIPTS.values(), ids=list(SCRIPTS))
def test_no_option_takes_a_secret(module):
    options = [s for a in module._build_parser()._actions for s in a.option_strings]
    risky = [o for o in options if ("token" in o or "password" in o) and "env" not in o]
    assert not risky


# ------------------------------------------------------------------- stand-ins
class Obj(SimpleNamespace):
    """An SDK object: attributes plus ``as_dict``."""

    def as_dict(self):
        return dict(vars(self))


def _sql_reply(columns, rows, state="SUCCEEDED"):
    return SimpleNamespace(
        statement_id="s1",
        status=SimpleNamespace(state=state, error=None),
        manifest=SimpleNamespace(
            schema=SimpleNamespace(
                columns=[SimpleNamespace(name=n, type_name=t) for n, t in columns]
            )
        ),
        result=SimpleNamespace(data_array=rows, next_chunk_index=None),
    )


def _sql(statement, **kwargs):
    if "table_lineage" in statement:
        return _sql_reply(
            [
                ("source_table_full_name", "STRING"),
                ("target_table_full_name", "STRING"),
            ],
            [["main.silver.a", "main.gold.fact_b"]],
        )
    if "system.billing.usage" in statement:
        return _sql_reply(
            [("usage_hour", "TIMESTAMP"), ("dbus", "DECIMAL")],
            [["2026-12-01T00:00:00Z", "30"]],
        )
    if "DESCRIBE DETAIL" in statement:
        return _sql_reply([("sizeInBytes", "LONG")], [["2048"]])
    return _sql_reply([("share_name", "STRING"), ("share_owner", "STRING")], [])


def fake_client():
    column = {"name": "id", "type_text": "bigint", "nullable": False}
    table = Obj(
        name="fact_b",
        table_type="MANAGED",
        data_source_format="DELTA",
        columns=[column],
    )
    job = Obj(
        job_id=7,
        settings={"name": "etl", "tasks": [{"task_key": "t", "notebook_task": {}}]},
    )
    source = base64.b64encode(b"%run ./common\ndbutils.widgets.text('a', '')").decode()
    notebook = Obj(object_type="NOTEBOOK", path="/Shared/nb", language="PYTHON")
    return SimpleNamespace(
        statement_execution=SimpleNamespace(execute_statement=_sql),
        workspace=SimpleNamespace(
            list=lambda path, recursive: [notebook],
            export=lambda path: SimpleNamespace(content=source),
        ),
        jobs=SimpleNamespace(
            list=lambda expand_tasks: [job],
            list_runs=lambda job_id: [Obj(state={"result_state": "FAILED"})],
        ),
        clusters=SimpleNamespace(
            list=lambda: [
                Obj(cluster_id="c1", spark_env_vars={"DB_PASSWORD": "hunter2"})
            ]
        ),
        catalogs=SimpleNamespace(list=lambda: [Obj(name="main")]),
        schemas=SimpleNamespace(list=lambda catalog_name: [Obj(name="gold")]),
        tables=SimpleNamespace(list=lambda catalog_name, schema_name: [table]),
        grants=SimpleNamespace(
            get=lambda kind, name, max_results, page_token: Obj(
                privilege_assignments=[{"principal": "p", "privileges": ["SELECT"]}]
            )
        ),
        metastores=SimpleNamespace(
            summary=lambda: SimpleNamespace(metastore_id="ms-1")
        ),
        registered_models=SimpleNamespace(list=lambda: [Obj(full_name="main.m.x")]),
        model_registry=SimpleNamespace(list_models=lambda: []),
        pipelines=SimpleNamespace(
            list_pipelines=lambda: [SimpleNamespace(pipeline_id="p", name="dlt")],
            get=lambda pipeline_id: Obj(spec={"continuous": True}),
        ),
        warehouses=SimpleNamespace(list=lambda: [Obj(id="w", enable_photon=True)]),
    )


@pytest.fixture
def live(monkeypatch, tmp_path):
    client = fake_client()
    monkeypatch.setattr(assessment, "workspace_client", lambda host, env: client)
    monkeypatch.chdir(tmp_path)
    return client


# ------------------------------------------------------------------ assessment
def test_workspace_client_reads_token_from_environment(monkeypatch):
    sdk = ModuleType("databricks.sdk")
    sdk.WorkspaceClient = lambda **kwargs: kwargs
    monkeypatch.setitem(sys.modules, "databricks.sdk", sdk)
    monkeypatch.setenv("MY_TOKEN", "value")

    made = assessment.workspace_client("https://adb.example", "MY_TOKEN")

    assert made == {"host": "https://adb.example", "token": "value"}
    with pytest.raises(assessment.cli.CliError):
        assessment.workspace_client("http://adb.example", "MY_TOKEN")


def test_live_inventory(live, tmp_path):
    assert assessment.main(["--warehouse-id", "wh"]) == 0

    out = tmp_path / "assessment-output"
    tables = assessment.outputs.read_csv(out / "unity_catalog_inventory.csv")
    assert tables[0]["depends_on"] == "main.silver.a"
    assert tables[0]["size_bytes"] == "2048"
    jobs = assessment.outputs.read_csv(out / "jobs_inventory.csv")
    assert jobs[0]["last_run_status"] == "FAILED"
    assert "continuous" in (out / "unsupported_features.md").read_text("utf-8")


def test_waves_put_dependencies_first_and_capacity_rounds_up():
    inventory = assessment.mock_inventory()
    plan = assessment.waves.plan_waves(
        assessment.wave_items(inventory),
        max_effort_days=10,
        labels=assessment.WAVE_LABELS,
    )
    order = [item for wave in plan for item in wave.items]
    assert order.index("main.silver.slot_cleansed") < order.index(
        "main.gold.fact_slot_revenue"
    )
    assert plan[-1].label == "Decommission Databricks workspace"

    average = assessment.average_active_dbu(
        [{"usage_hour": "1", "dbus": "20"}, {"usage_hour": "1", "dbus": "6"}]
    )
    assert average == 26
    assert assessment.capacity.lookup_sku(average, assessment.DBU_TABLE) == "F128"


# -------------------------------------------------------------------- notebook
def test_rewrite_maps_calls_and_leaves_strings_and_comments():
    cells = notebooks.parse_source(
        "# Databricks notebook source\n"
        "# dbutils.fs.ls in a comment\n"
        "note = 'dbutils.fs.ls in a string'\n"
        "dbutils.widgets.text('day', '2026-01-01')\n"
        "day = dbutils.widgets.get('day')\n"
        "dbutils.fs.ls('/x')\n"
        "key = dbutils.secrets.get('kv', 'k')\n"
        "dbutils.library.restartPython()\n"
    )
    result = notebooks.convert(cells, "a.py", apply_shim=True)
    code = result.cells[-1].source

    assert "# dbutils.fs.ls in a comment" in code
    assert "'dbutils.fs.ls in a string'" in code
    assert "notebookutils.fs.ls('/x')" in code
    assert "day = day" in code
    assert result.parameters == {"day": "2026-01-01"}
    assert result.cells[0].source == "day = '2026-01-01'"
    assert "'kv': \"https://<vault-name>" in result.cells[1].source
    for cell in result.cells:
        compile(cell.source, "a.py", "exec")
    wheres = {(r.where, r.note.split(":")[0]) for r in result.reviews}
    assert ("line 4", "widget `day` moved to the parameter cell") in wheres
    assert ("line 8", "unmapped call `dbutils.library.restartPython`") in wheres
    assert not any(r.where in ("line 2", "line 3") for r in result.reviews)


def test_notebook_folder_round_trip(tmp_path):
    source = tmp_path / "export"
    source.mkdir()
    (source / "q.sql").write_text(
        "-- Databricks notebook source\nSELECT 1\n", encoding="utf-8"
    )
    target = tmp_path / "out"

    code = notebooks.main(["--source-export", str(source), "--target-dir", str(target)])

    assert code == 0
    cells = json.loads((target / "q.ipynb").read_text("utf-8"))["cells"]
    assert "".join(cells[0]["source"]) == "%%sql\nSELECT 1"


# -------------------------------------------------------------------- workflow
def test_unmapped_and_dlt_tasks_are_kept_and_listed():
    job = {
        "settings": {
            "name": "j",
            "tasks": [
                {"task_key": "a", "brand_new_task": {}},
                {
                    "task_key": "b",
                    "depends_on": [{"task_key": "a"}],
                    "pipeline_task": {},
                },
            ],
        }
    }
    _, content, reviews = workflows.convert_job(job, GUID, "j")
    first, second = content["properties"]["activities"]

    assert [first["name"], second["name"]] == ["a", "b"]
    assert first["state"] == "InActive"
    assert second["dependsOn"][0]["activity"] == "a"
    assert any("brand_new_task" in r for r in reviews)
    assert any("pipeline_task" in r for r in reviews)


def test_condition_branch_nests_under_if():
    _, content, _ = workflows.convert_job(
        workflows.mock_jobs()["nightly_etl.json"], GUID, "x"
    )
    by_name = {a["name"]: a for a in content["properties"]["activities"]}

    assert "publish" not in by_name
    branch = by_name["check"]["typeProperties"]["ifTrueActivities"]
    assert [a["name"] for a in branch] == ["publish"]


def test_workflow_apply_sends_with_a_stand_in(monkeypatch, tmp_path):
    sent = []

    class Client:
        def post(self, url, body):
            sent.append(url)
            return {}

    monkeypatch.setattr(workflows.fabric, "FabricClient", Client)
    (tmp_path / "j.json").write_text(
        json.dumps(workflows.mock_jobs()["nightly_etl.json"]), encoding="utf-8"
    )
    base = ["--source-jobs-folder", str(tmp_path), "--target-workspace", GUID]
    base += ["--output-dir", str(tmp_path / "out")]

    assert workflows.main(base) == 0
    assert not sent
    assert workflows.main([*base, "--apply"]) == 0
    assert sent == [
        f"https://api.fabric.microsoft.com/v1/workspaces/{GUID}/dataPipelines"
    ]


# ------------------------------------------------------------------------- DDL
def test_types_and_array_refusal():
    assert ddl.convert_type("decimal(18,2)")[0] == "DECIMAL(18,2)"
    assert ddl.convert_type("timestamp")[0] == "DATETIME2(6)"
    assert ddl.convert_type("map<string,int>")[0] == "VARCHAR(MAX)"
    assert ddl.convert_type("interval day")[0] is None
    assert ddl.convert_type("array<string>") == (None, ddl.ARRAY_REASON)

    statement, notes = ddl.table_ddl(ddl.mock_dbsql_tables()[1])
    assert statement is None
    assert any("ARRAY is not supported" in n for n in notes)


def test_live_ddl(live, tmp_path):
    code = ddl.main(
        [
            "--source-host",
            "adb.example",
            "--target-warehouse",
            "wh",
            "--target-workspace",
            GUID,
        ]
    )

    assert code == 0
    text = (tmp_path / "output-ddl" / "main.gold.fact_b.sql").read_text("utf-8")
    assert "[id] BIGINT NOT NULL" in text


# ------------------------------------------------------------- catalog, backup
def test_live_catalog_export(live, tmp_path):
    assert catalog.main(["--metastore-id", "other"]) == 1
    assert catalog.main(["--metastore-id", "ms-1", "--warehouse-id", "wh"]) == 0

    grants = json.loads((tmp_path / "uc-export" / "grants.json").read_text("utf-8"))
    assert [g["securable_type"] for g in grants] == ["catalog", "schema", "table"]
    lineage = json.loads((tmp_path / "uc-export" / "lineage.json").read_text("utf-8"))
    assert lineage[0]["target_table_full_name"] == "main.gold.fact_b"


def test_redaction_and_safe_paths():
    cleaned = backup.redact(
        {
            "task_key": "load",
            "spark_env_vars": {"A": "plain", "B": "{{secrets/s/k}}"},
            "parameters": [{"name": "api_token", "default": "abc"}],
            "conf": "AccountKey=abc",
        }
    )
    assert cleaned["task_key"] == "load"
    assert cleaned["spark_env_vars"] == {"A": "***", "B": "{{secrets/s/k}}"}
    assert cleaned["parameters"][0]["default"] == "***"
    assert cleaned["conf"] == "***"

    path = backup.notebook_file("/../../etc/x", "PYTHON")
    assert path == Path("notebooks/etc/x.py")


def test_live_backup(live, tmp_path):
    assert backup.main([]) == 0

    out = tmp_path / "databricks-backup"
    assert "hunter2" not in (out / "clusters.json").read_text("utf-8")
    assert (out / "notebooks" / "Shared" / "nb.py").is_file()
    manifest = json.loads((out / "manifest.json").read_text("utf-8"))
    assert manifest["counts"]["jobs"] == 1


# ------------------------------------------------------------------ validation
def test_prediction_parity_rules():
    assert suite.compare_predictions([1, 0], [1, 0], "classification")[0]
    assert not suite.compare_predictions([1, 0], [1, 1], "classification")[0]
    assert suite.compare_predictions([1.0], [1.0 + 5e-7], "regression")[0]
    assert not suite.compare_predictions([1.0], [1.0 + 5e-6], "regression")[0]
    assert not suite.compare_predictions([1], [1, 2], "classification")[0]


def test_live_validation_fails_on_a_model_mismatch(live, monkeypatch, tmp_path):
    def execute(statement, **kwargs):
        if statement.startswith("SELECT COUNT"):
            return _sql_reply([("n", "LONG")], [["1"]])
        return _sql_reply([("id", "LONG")], [["1"]])

    live.statement_execution.execute_statement = execute
    monkeypatch.setattr(
        suite.validation.FabricWarehouseReader,
        "from_ids",
        lambda ws, wh: suite.validation.MockReader({"gold.t": [{"id": 1}]}),
    )
    mlflow, pyfunc, pandas = (
        ModuleType(n) for n in ("mlflow", "mlflow.pyfunc", "pandas")
    )
    current = []
    mlflow.set_tracking_uri = current.append
    mlflow.set_registry_uri = lambda uri: None
    pyfunc.load_model = lambda uri: SimpleNamespace(
        predict=lambda data: SimpleNamespace(
            tolist=lambda: [int(current[-1] == "fabric")]
        )
    )
    pandas.read_csv = lambda path: path
    for module in (mlflow, pyfunc, pandas):
        monkeypatch.setitem(sys.modules, module.__name__, module)
    (tmp_path / "t.yaml").write_text(
        "tables:\n  - {source: main.gold.t, target: gold.t, key: [id]}\n",
        encoding="utf-8",
    )
    (tmp_path / "m.yaml").write_text(
        "models:\n  - {name: m, type: classification, source_uri: a, "
        "target_uri: b, target_tracking_uri: fabric, holdout: h.csv}\n",
        encoding="utf-8",
    )

    code = suite.main(
        [
            "--tables-yaml",
            "t.yaml",
            "--models-yaml",
            "m.yaml",
            "--target-workspace",
            GUID,
            "--target-warehouse",
            GUID,
            "--source-warehouse-id",
            "wh",
        ]
    )

    report = (tmp_path / "validation-report.html").read_text("utf-8")
    assert code == 3
    assert "1 of 1 predictions differ" in report
    assert "1 of 2 tables passed" in report
