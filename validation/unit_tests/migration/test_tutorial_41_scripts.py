"""Tests for Tutorial 41's validation and backup scripts and its README commands.

No Azure SDK, ODBC driver or network: the live paths use stand-ins.
"""

import importlib.util
import json
import sys
from pathlib import Path
from types import ModuleType, SimpleNamespace
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[3]
TUTORIAL = ROOT / "docs/tutorials/41-synapse-to-fabric"


def _load(name: str, path: Path) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module  # dataclasses resolve annotations through this
    spec.loader.exec_module(module)
    return module


checker = _load("check_commands_t41", ROOT / "scripts/check_tutorial_commands.py")
SCRIPTS = {
    name: _load(f"t41_{name[:2]}", TUTORIAL / name)
    for name in (
        "01_assessment.py",
        "02_schema_conversion.py",
        "04_validation_suite.py",
        "05_backup_synapse_metadata.py",
    )
}
validation_suite = SCRIPTS["04_validation_suite.py"]
backup = SCRIPTS["05_backup_synapse_metadata.py"]
validation = validation_suite.validation
cli = validation_suite.cli

COMMANDS = [c for c in checker.find_commands(TUTORIAL / "README.md") if c.kind == "run"]
# New script -> what the README says its command writes.
OUTPUTS = {
    "04_validation_suite.py": ["validation-report.html"],
    "05_backup_synapse_metadata.py": ["synapse-backup/manifest.json"],
}


def test_readme_runs_every_script() -> None:
    assert {c.script for c in COMMANDS} == set(SCRIPTS)


@pytest.mark.parametrize("command", COMMANDS, ids=lambda c: f"{c.line}-{c.script}")
def test_readme_command_parses(command: Any) -> None:
    module = SCRIPTS[command.script]
    args = list(command.args)
    if command.script == "02_schema_conversion.py":
        module._parse_args(args)
    else:
        module._build_parser().parse_args(args)


@pytest.mark.parametrize(
    "command",
    [c for c in COMMANDS if c.script in OUTPUTS],
    ids=lambda c: c.script,
)
def test_readme_command_runs_in_mock_mode(
    command: Any, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.chdir(tmp_path)
    assert SCRIPTS[command.script].main([*command.args, "--mock-mode"]) == 0
    for output in OUTPUTS[command.script]:
        assert (tmp_path / output).is_file()


# -------------------------------------------------------------------- assessment
@pytest.mark.parametrize(
    ("args", "missing", "present"),
    [
        (["inventory"], ["--synapse-workspace", "--resource-group"], []),
        ([], ["--synapse-workspace", "--resource-group"], []),
        (
            ["inventory", "--synapse-workspace", "ws"],
            ["--resource-group"],
            ["--synapse-workspace"],
        ),
        (
            ["inventory", "--resource-group", "rg"],
            ["--synapse-workspace"],
            ["--resource-group"],
        ),
    ],
)
def test_inventory_needs_its_options(
    args: list[str],
    missing: list[str],
    present: list[str],
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    caplog: pytest.LogCaptureFixture,
) -> None:
    monkeypatch.chdir(tmp_path)
    assert SCRIPTS["01_assessment.py"].main(args) == 1
    assert all(option in caplog.text for option in missing)
    assert not any(option in caplog.text for option in present)
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize(
    ("durations", "sku", "note"),
    [
        (["499"], "F64", "499ms is comfortable"),
        (["500"], "F64", "500ms is between 500ms and 5s"),
        (["1000", "2000", "3000"], "F64", "2000ms is between 500ms and 5s"),
        (["5000"], "F64", "5000ms is between 500ms and 5s"),
        (["5001"], "F128", "5001ms exceeds the 5s"),
        (["n/a"], "F64", "no usable durations"),
        (None, "F64", "No query history provided"),
    ],
)
def test_capacity_note_matches_the_history(
    durations: list[str] | None, sku: str, note: str, tmp_path: Path
) -> None:
    inventory = tmp_path / "inventory.csv"
    inventory.write_text("size_gb\n1\n", encoding="utf-8")
    args = ["capacity-recommendation", "--inventory", str(inventory)]
    args += ["--dwu-baseline", "1000"]
    if durations is not None:
        history = tmp_path / "q.csv"
        history.write_text("\n".join(["duration_ms", *durations]), encoding="utf-8")
        args += ["--query-history-csv", str(history)]
    assert SCRIPTS["01_assessment.py"].main(args) == 0
    report = (tmp_path / "capacity-recommendation.md").read_text(encoding="utf-8")
    assert note in report
    assert f"**{sku}**" in report
    assert ("No query history provided" in report) is (durations is None)


# ------------------------------------------------------------- schema conversion
@pytest.mark.parametrize(
    ("source", "length", "target"),
    [
        ("binary", 16, "varbinary(16)"),
        ("varbinary", 16, "varbinary(16)"),
        ("varbinary", -1, "varbinary(max)"),
        ("rowversion", None, "varbinary(8)"),
        ("varchar", 50, "varchar(50)"),
        ("nvarchar", 100, "varchar(300)"),
        ("nvarchar", 2666, "varchar(7998)"),
        ("nvarchar", 2667, "varchar(max)"),
        ("nvarchar", -1, "varchar(max)"),
        ("nchar", 10, "char(30)"),
        ("nchar", 4000, "varchar(max)"),
        ("datetime", None, "datetime2(6)"),
        ("money", None, "decimal(19,4)"),
    ],
)
def test_converted_lengths(source: str, length: int | None, target: str) -> None:
    column = SCRIPTS["02_schema_conversion.py"].convert_column(
        {"column_name": "c", "data_type": source, "max_length": length}
    )
    assert column.target_type == target


@pytest.mark.parametrize(
    ("digits", "target", "warns"),
    [
        (0, "datetime2(0)", False),
        (3, "datetime2(3)", False),
        (6, "datetime2(6)", False),
        (7, "datetime2(6)", True),
        (None, "datetime2(6)", True),
    ],
)
def test_datetime2_precision(digits: int | None, target: str, warns: bool) -> None:
    column = SCRIPTS["02_schema_conversion.py"].convert_column(
        {"column_name": "c", "data_type": "datetime2", "dt_precision": digits}
    )
    assert column.target_type == target
    assert bool(column.warning) is warns


def test_tinyint_becomes_smallint() -> None:
    # INFORMATION_SCHEMA reports a numeric precision for integer types.
    column = SCRIPTS["02_schema_conversion.py"].convert_column(
        {"column_name": "c", "data_type": "tinyint", "num_precision": 3}
    )
    assert column.target_type == "smallint"
    assert "no tinyint type" in column.warning


def test_widened_column_warning_names_both_lengths() -> None:
    column = SCRIPTS["02_schema_conversion.py"].convert_column(
        {"column_name": "c", "data_type": "nvarchar", "max_length": 100}
    )
    assert "varchar(300)" in column.warning and "varchar(100)" in column.warning


# -------------------------------------------------------------------- validation
class _Cursor:
    """Answers the COUNT_BIG and TOP queries for one two-row table."""

    def __init__(self, rows: list[tuple[int, str]]) -> None:
        self.rows = rows

    def execute(self, sql: str) -> None:
        if "COUNT_BIG" in sql:
            self.description = [("n",)]
            self.result = [(len(self.rows),)]
        else:
            assert sql.startswith("SELECT TOP (1000) * FROM [dbo].[t]")
            self.description = [("id",), ("name",)]
            self.result = self.rows

    def fetchall(self) -> list[tuple[Any, ...]]:
        return self.result

    def close(self) -> None:
        pass


LIVE_ARGS = [
    "--tables-yaml",
    "tables.yaml",
    "--target-workspace",
    "ws",
    "--target-warehouse",
    "wh",
]


def _live(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, target_name: str
) -> dict[str, Any]:
    monkeypatch.chdir(tmp_path)
    (tmp_path / "tables.yaml").write_text(
        "tables:\n  - {source: dbo.t, target: dbo.t, key: [id]}\n", encoding="utf-8"
    )
    monkeypatch.setenv("SYN_CONN", "Server=x;Pwd=hunter2")
    seen: dict[str, Any] = {}

    def connect(conn: str, **options: Any) -> Any:
        seen.update(conn=conn, options=options)
        return SimpleNamespace(cursor=lambda: _Cursor([(1, "a"), (2, "b")]))

    monkeypatch.setitem(sys.modules, "pyodbc", SimpleNamespace(connect=connect))

    def from_ids(workspace: str, warehouse: str) -> Any:
        seen["ids"] = (workspace, warehouse)
        rows = [{"id": 1, "name": "a"}, {"id": 2, "name": target_name}]
        return validation.MockReader({"dbo.t": rows})

    monkeypatch.setattr(validation.FabricWarehouseReader, "from_ids", from_ids)
    return seen


@pytest.mark.parametrize(("target_name", "code"), [("b", 0), ("changed", 3)])
def test_live_validation(
    target_name: str, code: int, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    seen = _live(monkeypatch, tmp_path, target_name)
    assert validation_suite.main(LIVE_ARGS) == code
    assert seen["conn"] == "Server=x;Pwd=hunter2"
    assert seen["options"] == {"autocommit": True}
    assert seen["ids"] == ("ws", "wh")
    report = (tmp_path / "validation-report.html").read_text(encoding="utf-8")
    assert ("FAILED" in report) is (code == 3)
    assert "hunter2" not in report


def test_connection_error_does_not_log_the_secret(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    caplog: pytest.LogCaptureFixture,
) -> None:
    _live(monkeypatch, tmp_path, "b")

    def refuse(conn: str, **_: Any) -> None:
        raise RuntimeError("28000", f"login failed for {conn}")

    monkeypatch.setitem(sys.modules, "pyodbc", SimpleNamespace(connect=refuse))
    assert validation_suite.main([*LIVE_ARGS, "--verbose"]) == 1
    assert "28000" in caplog.text
    assert "hunter2" not in caplog.text


def test_live_validation_needs_target_options() -> None:
    assert validation_suite.main(["--tables-yaml", "t.yaml"]) == 1


# ------------------------------------------------------------------------ backup
@pytest.mark.parametrize(
    "text",
    [
        "Server=x;Password=hunter2;Encrypt=yes",
        "Server=x;pwd = hunter2",
        'Server=x;Password="hun;ter2";Encrypt=yes',
        "Server=x;Password={hun;ter2}",
        "AccountName=a;AccountKey=hunter2==;EndpointSuffix=core.windows.net",
        "Endpoint=sb://x/;SharedAccessKeyName=n;SharedAccessKey=hunter2=",
        "https://a.blob.core.windows.net/c?sv=2024&sig=hunter2%3D&se=2030",
        "BlobEndpoint=https://a/;SharedAccessSignature=sv=1&sig=hunter2",
        "postgresql://loader:hunter2@host/db",
    ],
)
def test_connection_string_secrets_are_removed(text: str) -> None:
    clean = backup.strip_text(text)
    assert backup.REDACTED in clean
    assert "hunter2" not in clean and "ter2" not in clean


def test_text_around_a_secret_is_kept() -> None:
    assert backup.strip_text("Server=x;Password=p;Encrypt=yes") == (
        f"Server=x;Password={backup.REDACTED};Encrypt=yes"
    )
    name_only = "SharedAccessKeyName=reader;secretName=sql"
    assert backup.strip_text(name_only) == name_only


def test_secure_strings_and_secret_keys() -> None:
    reference = {"type": "AzureKeyVaultSecret", "secretName": "sql"}
    clean = backup.strip_secrets(
        {
            "password": reference,
            "other": {"type": "SecureString", "value": "hunter2"},
            "servicePrincipalKey": "hunter2",
            "headers": [{"Authorization": "Bearer hunter2"}],
            "timeout": 30,
        }
    )
    assert "hunter2" not in json.dumps(clean)
    assert clean["password"] == reference
    assert clean["other"]["type"] == "SecureString"
    assert clean["timeout"] == 30


def test_artifact_names_become_safe_distinct_files() -> None:
    used: set[str] = set()
    names = [
        backup.safe_name(n, used)
        for n in ["pl_load", "PL_LOAD", "../../etc/passwd", "a/b", "a_b", "CON", ""]
    ]
    assert names[0] == "pl_load"
    assert len({n.lower() for n in names}) == len(names)
    for name in names:
        assert not set(name) & set('/\\:*?"<>|')
        assert not name.startswith(".") and name.upper() != "CON"


def test_mock_backup_has_counts_and_no_secrets(tmp_path: Path) -> None:
    assert backup.main(["--mock-mode", "--output", str(tmp_path)]) == 0
    manifest = json.loads((tmp_path / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["counts"] == {
        "pipelines": 1,
        "notebooks": 1,
        "linked_services": 2,
        "datasets": 1,
        "triggers": 1,
    }
    for names in manifest["files"].values():
        assert all((tmp_path / name).is_file() for name in names)
    written = "".join(p.read_text(encoding="utf-8") for p in tmp_path.rglob("*.json"))
    assert "not-a-real-key" not in written
    assert "AccountName=sample" in written and "sql-loader" in written


def _fake_sdk(monkeypatch: pytest.MonkeyPatch, client: Any) -> list[str]:
    endpoints: list[str] = []

    def make_client(_credential: Any, endpoint: str) -> Any:
        endpoints.append(endpoint)
        return client

    monkeypatch.setitem(
        sys.modules,
        "azure.synapse.artifacts",
        SimpleNamespace(ArtifactsClient=make_client),
    )
    monkeypatch.setitem(
        sys.modules,
        "azure.identity",
        SimpleNamespace(DefaultAzureCredential=lambda: None),
    )
    return endpoints


def _client(linked_services: Any) -> SimpleNamespace:
    def group(method: str, *items: dict[str, Any]) -> SimpleNamespace:
        resources = [
            SimpleNamespace(serialize=lambda keep_readonly, item=item: item)
            for item in items
        ]
        return SimpleNamespace(**{method: lambda: resources})

    return SimpleNamespace(
        pipeline=group("get_pipelines_by_workspace", {"name": "pl"}),
        notebook=group("get_notebooks_by_workspace"),
        linked_service=linked_services(group),
        dataset=group("get_datasets_by_workspace"),
        trigger=group("get_triggers_by_workspace"),
    )


def test_live_backup(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    linked = {
        "name": "ls",
        "properties": {"typeProperties": {"connectionString": "Pwd=hunter2"}},
    }
    client = _client(lambda g: g("get_linked_services_by_workspace", linked))
    endpoints = _fake_sdk(monkeypatch, client)
    assert backup.main(["--workspace", "syn1", "--output", str(tmp_path)]) == 0
    assert endpoints == ["https://syn1.dev.azuresynapse.net"]
    saved = (tmp_path / "linked_services/ls.json").read_text(encoding="utf-8")
    assert "hunter2" not in saved and backup.REDACTED in saved
    assert (tmp_path / "pipelines/pl.json").is_file()


def test_live_backup_listing_failure(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    def forbidden() -> None:
        raise PermissionError("403")

    client = _client(
        lambda _g: SimpleNamespace(get_linked_services_by_workspace=forbidden)
    )
    _fake_sdk(monkeypatch, client)
    assert backup.main(["--workspace", "syn1", "--output", str(tmp_path)]) == 1
    assert not (tmp_path / "manifest.json").exists()


def test_workspace_must_be_a_name(monkeypatch: pytest.MonkeyPatch) -> None:
    endpoints = _fake_sdk(monkeypatch, None)
    assert backup.main(["--workspace", "evil.example/x"]) == 1
    assert endpoints == []


@pytest.mark.parametrize(
    "line",
    [
        "spark.conf.set('fs.azure.account.key.a.dfs.core.windows.net', 'S3CRET')",
        'spark.conf.set("fs.azure.sas.c.a.blob.core.windows.net", "S3CRET")',
        'props = {"user": "u", "password": "S3CRET"}',
        "sig = 'S3CRET'",
        "Uid=u;PWD={x}S3CRET};",
    ],
)
def test_backup_strips_secrets_written_in_notebook_code(line: str) -> None:
    assert "S3CRET" not in backup.strip_text(line)
