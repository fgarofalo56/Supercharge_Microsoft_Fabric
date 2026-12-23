"""Tests for docs/tutorials/_migration_common. No vendor SDK or network needed."""

import argparse
import base64
import csv
import dataclasses
import importlib.util
import json
import logging
import sqlite3
import sys
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from uuid import UUID

import pytest

TUTORIALS = Path(__file__).resolve().parents[3] / "docs/tutorials"
sys.path.insert(0, str(TUTORIALS))

from _migration_common import (
    capacity,
    cli,
    fabric,
    outputs,
    scoring,
    validation,
    waves,
)

GUID = "11111111-2222-3333-4444-555555555555"
NOW = datetime(2026, 1, 2, 3, 4, 5, tzinfo=timezone.utc)


# ------------------------------------------------------------------------- cli
def _parser() -> argparse.ArgumentParser:
    parser = cli.build_parser("Do a thing.")
    parser.add_argument("--target-workspace")
    return parser


def test_parser_has_common_options_and_the_live_label() -> None:
    args = _parser().parse_args(["--mock-mode", "--verbose"])
    assert args.mock_mode and args.verbose
    help_text = " ".join(_parser().format_help().split())
    assert "has not been run against a real source" in help_text
    offline = cli.build_parser("Local only.", live_path=False).format_help()
    assert "real source" not in offline
    bare = argparse.ArgumentParser()
    cli.add_common_options(bare)
    assert bare.parse_args([]).mock_mode is False


def test_require_args_is_skipped_in_mock_mode() -> None:
    cli.require_args(_parser().parse_args(["--mock-mode"]), "target_workspace")
    with pytest.raises(cli.CliError, match="--target-workspace"):
        cli.require_args(_parser().parse_args([]), "target_workspace")


def test_read_secret(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MY_TOKEN", " abc ")
    assert cli.read_secret("MY_TOKEN") == "abc"
    monkeypatch.delenv("MY_TOKEN")
    with pytest.raises(cli.CliError, match="MY_TOKEN"):
        cli.read_secret("MY_TOKEN")


@pytest.mark.parametrize("pasted", ["dapi0123456789abcdef", "pa ss;word", ""])
def test_read_secret_never_echoes_a_pasted_value(pasted: str) -> None:
    with pytest.raises(cli.CliError) as error:
        cli.read_secret(pasted)
    assert not pasted or pasted not in str(error.value)


def test_missing_sdk_and_require_module() -> None:
    message = str(cli.missing_sdk("boto3"))
    assert "pip install boto3" in message and "--mock-mode" in message
    assert cli.require_module("json", "json") is json
    with pytest.raises(cli.CliError, match="pip install nope-pkg"):
        cli.require_module("no_such_module_xyz", "nope-pkg")


@pytest.mark.parametrize(
    "raised, code",
    [
        (None, cli.EXIT_OK),
        (cli.CliError("bad input"), cli.EXIT_ERROR),
        (FileNotFoundError("no file"), cli.EXIT_ERROR),
    ],
)
def test_run_main_exit_codes(raised: Exception | None, code: int) -> None:
    def body(_args: argparse.Namespace) -> None:
        if raised:
            raise raised

    assert cli.run_main(_parser(), body, ["--mock-mode"]) == code


def test_run_main_passes_the_return_value_and_usage_errors() -> None:
    failed = cli.EXIT_VALIDATION_FAILED
    assert cli.run_main(_parser(), lambda _a: failed, []) == 3
    with pytest.raises(SystemExit) as error:
        cli.run_main(_parser(), lambda _a: 0, ["--nope"])
    assert error.value.code == cli.EXIT_USAGE


def test_stdout_guard_and_logging() -> None:
    cli.ensure_utf8_stdout()
    cli.setup_logging(verbose=True)
    assert logging.getLogger().level == logging.DEBUG
    cli.setup_logging()
    assert logging.getLogger().level == logging.INFO


# --------------------------------------------------------------------- outputs
def test_csv_round_trip_quotes_everything(tmp_path: Path) -> None:
    path = outputs.write_csv(tmp_path / "a" / "b.csv", [{"n": "x,y", "m": 1}])
    assert path.read_text(encoding="utf-8").splitlines() == ['"n","m"', '"x,y","1"']
    assert outputs.read_csv(path) == [{"n": "x,y", "m": "1"}]
    empty = outputs.write_csv(tmp_path / "e.csv", [], fieldnames=["n"])
    with empty.open(encoding="utf-8", newline="") as handle:
        assert list(csv.reader(handle)) == [["n"]]


def test_json_markdown_and_text(tmp_path: Path) -> None:
    @dataclasses.dataclass
    class Row:
        when: date
        size: Decimal
        where: Path
        tags: set[str]

    row = Row(date(2026, 1, 2), Decimal("1.5"), Path("a"), {"b", "a"})
    data = json.loads(
        outputs.write_json(tmp_path / "x.json", [row]).read_text(encoding="utf-8")
    )
    assert data == [
        {"when": "2026-01-02", "size": "1.5", "where": "a", "tags": ["a", "b"]}
    ]
    with pytest.raises(TypeError):
        outputs.write_json(tmp_path / "y.json", object())
    table = outputs.markdown_table(["a"], [["x|y\nz"]])
    assert table.splitlines()[-1] == "| x\\|y z |"
    md = outputs.write_markdown(tmp_path / "m.md", ["# T", "é"])
    assert md.read_bytes() == "# T\né\n".encode()
    assert outputs.write_text(tmp_path / "t.txt", "ok").read_text() == "ok"
    assert outputs.generated_line(NOW) == "Generated 2026-01-02T03:04:05Z"


def test_html_is_escaped(tmp_path: Path) -> None:
    table = outputs.HtmlTable(["<h>"], [["<script>"]])
    assert "<script>" not in outputs.html_table(table)
    page = outputs.write_html(
        tmp_path / "r.html", "<t>", [("<s>", "<img>"), ("T", table)]
    ).read_text(encoding="utf-8")
    assert "<img>" not in page and "&lt;img&gt;" in page and "&lt;script&gt;" in page


# -------------------------------------------------------- scoring and capacity
def test_bands_match_tutorial_41() -> None:
    script = TUTORIALS / "41-synapse-to-fabric/01_assessment.py"
    spec = importlib.util.spec_from_file_location("t41_for_bands", script)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    assert list(scoring.COMPLEXITY_BANDS) == module.COMPLEXITY_BANDS
    assert scoring.EFFORT_DAYS_PER_BAND == module.EFFORT_DAYS_PER_BAND
    for score in (0, 10, 11, 30, 31, 70, 71, 10**10):
        assert scoring.band_for_score(score) == module._band_for_score(score)


def test_effort_days() -> None:
    assert scoring.effort_days("Very Hard") == 7.0
    assert scoring.effort_days("") == 1.5


def test_sku_lookup(capsys: pytest.CaptureFixture[str]) -> None:
    table = [(100, "F8"), (500, "F32")]
    assert [capacity.lookup_sku(v, table) for v in (100, 101, 9999)] == [
        "F8",
        "F32",
        "F32",
    ]
    assert capacity.SIZING_NOTE in capsys.readouterr().out
    for bad_value, bad_table in ((-1, table), (1, []), (1, [(5, "F3")])):
        with pytest.raises(cli.CliError):
            capacity.lookup_sku(bad_value, bad_table)


def test_sku_ladder() -> None:
    assert capacity.larger_sku("F8", "F64") == "F64"
    assert capacity.step_sku("F64", 1) == "F128"
    assert capacity.step_sku("F2", -1) == "F2"
    assert capacity.step_sku("F2048", 3) == capacity.F_SKUS[-1]


# ----------------------------------------------------------------------- waves
def _item(name: str, effort: float = 1.0, *deps: str, **extra: Any) -> waves.WaveItem:
    return waves.WaveItem(name, effort, deps, **extra)


def _placed(plan: list[waves.Wave]) -> list[list[str]]:
    return [w.items for w in plan]


def test_waves_follow_dependencies_and_the_effort_limit() -> None:
    plan = waves.plan_waves(
        [_item("c", 1, "b"), _item("b", 1, "a"), _item("a"), _item("d")],
        max_effort_days=2,
    )
    assert _placed(plan) == [["a", "d"], ["b"], ["c"]]
    assert [w.number for w in plan] == [1, 2, 3]


def test_dependency_cycle_is_kept_together_and_reported() -> None:
    plan = waves.plan_waves(
        [
            _item("a", 1, "b"),
            _item("b", 1, "a"),
            _item("c", 1, "a"),
            _item("s", 1, "s"),
        ],
        max_effort_days=10,
    )
    assert sorted(i for wave in _placed(plan) for i in wave) == ["a", "b", "c", "s"]
    assert _placed(plan) == [["a", "b", "s"], ["c"]]
    notes = " ".join(plan[0].notes)
    assert "cycle, migrate together: a, b" in notes and "together: s" in notes


def test_item_over_the_limit_gets_its_own_wave() -> None:
    plan = waves.plan_waves(
        [_item("a"), _item("big", 12), _item("c")], max_effort_days=10
    )
    assert _placed(plan) == [["a"], ["big"], ["c"]]
    assert "Over the per-wave limit (effort 12 days > 10): big" in plan[1].notes[0]


def test_second_limit_and_external_dependency() -> None:
    plan = waves.plan_waves(
        [_item("a", load=3.0), _item("b", load=3.0), _item("c", 1, "gone", load=9.0)],
        max_effort_days=10,
        max_load=5,
        load_name="egress TB",
    )
    assert _placed(plan) == [["a"], ["b"], ["c"]]
    assert "egress TB 9 > 5" in " ".join(plan[2].notes)
    assert "external object `gone`" in " ".join(plan[2].notes)


def test_labels_order_empty_stages_and_moved_items() -> None:
    plan = waves.plan_waves(
        [_item("report", stage=2), _item("etl", 1, "report", stage=1), _item("src")],
        max_effort_days=10,
        labels=["Sources", "ETL", "Reports", "Cutover"],
    )
    assert [(w.label, w.items) for w in plan] == [
        ("Sources", ["src"]),
        ("ETL", []),
        ("Reports", ["report"]),
        ("Reports", ["etl"]),
        ("Cutover", []),
    ]
    assert "etl moved from 'ETL' to 'Reports'" in plan[3].notes[0]


def test_long_chain_does_not_recurse() -> None:
    items = [_item("n0")] + [_item(f"n{i}", 1, f"n{i - 1}") for i in range(1, 3000)]
    assert len(waves.plan_waves(items, max_effort_days=5)) == 3000


@pytest.mark.parametrize(
    "items, limit",
    [
        ([_item("a"), _item("a")], 1),
        ([_item("a", -1)], 1),
        ([_item("a", stage=1)], 1),
        ([_item("a")], 0),
    ],
)
def test_bad_wave_input(items: list[waves.WaveItem], limit: float) -> None:
    with pytest.raises(cli.CliError):
        waves.plan_waves(items, max_effort_days=limit)


def test_waves_markdown(tmp_path: Path) -> None:
    plan = waves.plan_waves(
        [_item("a", load=2.0), _item("b", 1, "x")],
        max_effort_days=5,
        labels=["First", "Last"],
    )
    text = waves.write_waves_md(
        tmp_path / "migration-waves.md",
        plan,
        script="01.py",
        load_label="Egress (TB)",
        now=NOW,
    ).read_text(encoding="utf-8")
    assert "## Wave 1: First" in text and "## Wave 2: Last" in text
    assert "_Generated 2026-01-02T03:04:05Z by 01.py_" in text
    assert "**Total Egress (TB):** 2.00" in text and "- WARNING: b depends" in text


# ------------------------------------------------------------------ tables.yaml
YAML = """
tables:
  - source: dbo.t
    target: dbo.t
    key: [id]
    columns: [id, v]
    aggregates:
      - {name: total, source_sql: "SELECT SUM(v) FROM dbo.t;", target_sql: SELECT 1}
"""


def test_load_tables(tmp_path: Path) -> None:
    path = tmp_path / "tables.yaml"
    path.write_text(YAML, encoding="utf-8")
    [spec] = validation.load_tables(path)
    assert spec == validation.TableSpec(
        "dbo.t",
        "dbo.t",
        ("id",),
        ("id", "v"),
        (validation.Aggregate("total", "SELECT SUM(v) FROM dbo.t", "SELECT 1"),),
    )


@pytest.mark.parametrize(
    "body",
    [
        "tables: []",
        "- a",
        "tables: [",
        "tables: [{source: a, target: b}]",
        "tables: [{source: 'a; DROP TABLE x', target: b, key: [id]}]",
        "tables: [{source: a, target: 'b]--', key: [id]}]",
        "tables: [{source: a, target: b, key: id}]",
        "tables: [{source: a, target: b, key: [t.id]}]",
        "tables: [{source: a, target: b, key: [id], aggregates: [{name: x}]}]",
        "tables: [{source: a, target: b, key: [id], aggregates: "
        "[{name: x, source_sql: 'DELETE FROM a', target_sql: SELECT 1}]}]",
        "tables: [{source: a, target: b, key: [id], aggregates: "
        "[{name: x, source_sql: 'SELECT 1; DROP TABLE a', target_sql: SELECT 1}]}]",
        "tables: !!python/object/apply:os.system [echo]",
    ],
)
def test_load_tables_rejects_bad_input(tmp_path: Path, body: str) -> None:
    path = tmp_path / "tables.yaml"
    path.write_text(body, encoding="utf-8")
    with pytest.raises(cli.CliError):
        validation.load_tables(path)


def test_quote_identifier() -> None:
    assert validation.quote_identifier("dbo.fact") == "[dbo].[fact]"
    assert validation.quote_identifier("a.b.c", "ansi") == '"a"."b"."c"'
    assert validation.quote_identifier("my-proj.d.t", "backtick") == "`my-proj`.`d`.`t`"
    for bad in ("a b", "a.b.c.d", "a]", "x\n", ""):
        with pytest.raises(cli.CliError):
            validation.quote_identifier(bad)


# ------------------------------------------------------------------ comparison
SPEC = validation.TableSpec("s.t", "w.t", ("id",))


def _readers(
    source: list[dict[str, Any]], target: list[dict[str, Any]]
) -> tuple[validation.MockReader, validation.MockReader]:
    return (
        validation.MockReader({"s.t": source}),
        validation.MockReader({"w.t": target}),
    )


def _hash_check(
    source: list[dict[str, Any]], target: list[dict[str, Any]]
) -> validation.CheckResult:
    return validation.check_sample_hash(SPEC, *_readers(source, target))


def test_matching_tables_pass() -> None:
    rows = [{"id": 2, "v": "b"}, {"id": 1, "v": "a"}]
    report = validation.run_validation([SPEC], *_readers(rows, rows[::-1]))
    assert report.passed and report.exit_code == cli.EXIT_OK
    assert "sample of up to 1000 rows" in report.summary()


def test_count_mismatch_fails() -> None:
    report = validation.run_validation(
        [SPEC], *_readers([{"id": 1}, {"id": 2}], [{"id": 1}])
    )
    checks = {c.name: c for c in report.tables[0].checks}
    assert not checks["row count"].passed
    assert checks["row count"].detail == "source 2, target 1"
    assert report.exit_code == cli.EXIT_VALIDATION_FAILED


def test_changed_value_fails_and_names_the_key() -> None:
    result = _hash_check(
        [{"id": 1, "v": "a"}, {"id": 2, "v": "b"}],
        [{"id": 1, "v": "a"}, {"id": 2, "v": "B"}],
    )
    assert not result.passed
    assert "1 keys differ (first: 2)" in result.detail


@pytest.mark.parametrize(
    "left, right",
    [
        (Decimal("1.50"), Decimal("1.5")),
        (Decimal("1.50"), 1.5),
        (Decimal("1.50"), "1.5"),
        (100, Decimal("1E+2")),
        (True, 1),
        (0.1 + 0.2, Decimal("0.3")),
        ("2026-01-02T03:04:05Z", "2026-01-02 03:04:05.000000"),
        ("2026-01-02 05:04:05+02:00", datetime(2026, 1, 2, 3, 4, 5)),
        ("2026-01-02 03:04:05 UTC", NOW),
        (date(2026, 1, 2), datetime(2026, 1, 2)),
        (UUID(GUID), GUID.upper()),
        (b"ab", bytearray(b"ab")),
    ],
)
def test_equal_values_formatted_differently(left: Any, right: Any) -> None:
    assert _hash_check([{"id": 1, "v": left}], [{"id": 1, "v": right}]).passed


@pytest.mark.parametrize(
    "left, right",
    [
        (None, ""),
        (None, "null"),
        (None, 0),
        ("007", "7"),
        ("1.50", "1.5"),
        ("a ", "a"),
        ("2026-01-02T03:04:05", "2026-01-02T03:04:06"),
    ],
)
def test_different_values_stay_different(left: Any, right: Any) -> None:
    assert not _hash_check([{"id": 1, "v": left}], [{"id": 1, "v": right}]).passed


def test_column_case_columns_and_duplicate_keys() -> None:
    assert _hash_check([{"id": 1, "v": 1}], [{"id": 1, "v": 1}]).passed
    upper = validation.MockReader({"w.t": [{"id": 1, "V": 1}]})
    lower = validation.MockReader({"s.t": [{"id": 1, "v": 1}]})
    assert validation.check_sample_hash(SPEC, lower, upper).passed
    assert (
        "columns differ: v, w"
        in _hash_check([{"id": 1, "v": 1}], [{"id": 1, "w": 1}]).detail
    )
    duplicated = [{"id": 1}, {"id": 1}]
    assert "not unique" in _hash_check(duplicated, duplicated).detail
    assert _hash_check([], []).passed
    assert not _hash_check([{"id": 1}], []).passed


def test_value_and_hash_helpers() -> None:
    assert validation.normalise_value(None) != validation.normalise_value("")
    assert validation.normalise_value(Decimal("-0.00")) == "n:0"
    assert validation.normalise_value(float("nan")) == "n:NaN"
    assert validation.normalise_value(timedelta(seconds=2)) == "i:2.0"
    assert validation.normalise_value({"b": 1, "a": [2]}).startswith("o:")
    assert validation.normalise_value("x", "number") == "s:x"
    assert validation.column_kinds([{"a": "1"}, {"a": 1, "b": NOW}]) == {
        "a": "number",
        "b": "time",
    }
    # A delimiter inside a value cannot shift it into the next column.
    assert validation.row_hash({"a": "x|y", "b": "z"}, ["a", "b"]) != (
        validation.row_hash({"a": "x", "b": "y|z"}, ["a", "b"])
    )


@pytest.mark.parametrize(
    "passed, total, ok",
    [(19, 20, True), (18, 20, False), (94, 100, False), (0, 0, False)],
)
def test_the_95_percent_boundary(passed: int, total: int, ok: bool) -> None:
    assert validation.meets_pass_rule(passed, total) is ok


@pytest.mark.parametrize("bad, code", [(1, 0), (2, 3)])
def test_report_applies_the_boundary(bad: int, code: int) -> None:
    good = validation.CheckResult("row count", True, "")
    fail = validation.CheckResult("row count", False, "")
    tables = [
        validation.TableResult("s", "t", [fail if i < bad else good]) for i in range(20)
    ]
    assert validation.ValidationReport(tables, 10).exit_code == code


AGG = validation.Aggregate("total", "SELECT src", "SELECT tgt")


def _agg(left: list[tuple], right: list[tuple], seconds: float = 0.1) -> list[bool]:
    source = validation.MockReader({}, {"SELECT src": left}, seconds=0.1)
    target = validation.MockReader({}, {"SELECT tgt": right}, seconds=seconds)
    return [c.passed for c in validation.check_aggregate(AGG, source, target)]


def test_aggregate_tolerance_order_and_latency() -> None:
    assert _agg([("a", 100000.0), ("b", 2)], [("b", 2), ("a", 100000.5)]) == [True] * 2
    assert _agg([(100000,)], [(100002,)]) == [False, True]
    assert _agg([(1,)], [(1,), (1,)]) == [False, True]
    assert _agg([(None,)], [(0,)]) == [False, True]
    assert _agg([(1,)], [(1,)], seconds=0.2) == [True, True]
    assert _agg([(1,)], [(1,)], seconds=0.21) == [True, False]


def test_engine_errors_fail_the_check_and_cli_errors_propagate() -> None:
    spec = validation.TableSpec("s.t", "w.missing", ("id",), aggregates=(AGG,))
    report = validation.run_validation([spec], *_readers([{"id": 1}], [{"id": 1}]))
    assert [c.passed for c in report.tables[0].checks] == [False, False, False]
    assert "LookupError" in report.tables[0].checks[0].detail

    def no_sdk(_table: str) -> int:
        raise cli.missing_sdk("x")

    broken = SimpleNamespace(row_count=no_sdk)
    with pytest.raises(cli.CliError):
        validation.run_validation([SPEC], broken, broken)
    with pytest.raises(cli.CliError):
        validation.run_validation([], broken, broken)
    with pytest.raises(cli.CliError):
        validation.run_validation([SPEC], broken, broken, sample_size=0)


def test_mock_tables_and_readers_pass(tmp_path: Path) -> None:
    specs = validation.mock_tables()
    report = validation.run_validation(specs, *validation.mock_readers(specs))
    assert report.passed and all(t.passed for t in report.tables)
    custom = [validation.TableSpec("a.x", "b.y", ("k",), ("k", "v"), (AGG,))]
    assert validation.run_validation(custom, *validation.mock_readers(custom)).passed
    path = validation.write_html_report(
        tmp_path / "r.html",
        report,
        extra_sections=[("Models", "<none>")],
        now=NOW,
    )
    text = path.read_text(encoding="utf-8")
    assert "PASSED: 2 of 2" in text and "&lt;none&gt;" in text
    assert "content hash" in text and "Generated 2026-01-02T03:04:05Z" in text


def test_dbapi_reader_over_sqlite() -> None:
    connection = sqlite3.connect(":memory:")
    connection.execute("CREATE TABLE t (id INTEGER, v TEXT, extra TEXT)")
    connection.executemany("INSERT INTO t VALUES (?,?,?)", [(2, "b", ""), (1, "a", "")])
    ticks = iter([10.0, 10.5])
    reader = validation.DbApiReader(connection, clock=lambda: next(ticks))
    assert reader.row_count("t") == 2
    assert reader.sample_rows("t", ["id"], ["v"], 1) == [{"id": 1, "v": "a"}]
    assert reader.sample_rows("t", ["id"], None, 5)[1]["v"] == "b"
    assert reader.query("SELECT COUNT(*) FROM t") == validation.QueryResult([(2,)], 0.5)
    with pytest.raises(cli.CliError):
        reader.query("DROP TABLE t")
    with pytest.raises(cli.CliError):
        validation.DbApiReader(connection, style="nope")


def test_fabric_warehouse_reader_speaks_tsql() -> None:
    reader = validation.FabricWarehouseReader(object())
    assert reader.sample_sql("dbo.t", ["id"], ["v"], 5) == (
        "SELECT TOP (5) [id], [v] FROM [dbo].[t] ORDER BY [id]"
    )


def test_fabric_warehouse_reader_from_ids(monkeypatch: pytest.MonkeyPatch) -> None:
    client = SimpleNamespace(warehouse_endpoint=lambda ws, wh: ("host", "wh"))
    monkeypatch.setattr(validation, "connect_warehouse", lambda s, d: (s, d))
    reader = validation.FabricWarehouseReader.from_ids(GUID, GUID, client)
    assert reader._connection == ("host", "wh")


def test_validation_options_are_optional() -> None:
    parser = cli.build_parser("v")
    validation.add_validation_options(parser)
    args = parser.parse_args(["--mock-mode"])
    assert args.sample_size == 1000 and args.tables_yaml is None


# ---------------------------------------------------------------------- fabric
class _Credential:
    def get_token(self, scope: str) -> SimpleNamespace:
        return SimpleNamespace(token=f"tok:{scope}")


def _response(status: int, body: Any = None, **headers: str) -> fabric.Response:
    raw = b"" if body is None else json.dumps(body).encode()
    return fabric.Response(
        status, {k.replace("_", "-"): v for k, v in headers.items()}, raw
    )


def _client(*replies: fabric.Response, **extra: Any) -> tuple[Any, list, list]:
    calls: list[tuple[str, str, Any]] = []
    sleeps: list[float] = []
    queue = list(replies)

    def transport(method: str, url: str, headers: Any, body: Any) -> fabric.Response:
        assert headers["Authorization"].startswith("Bearer tok:")
        calls.append((method, url, json.loads(body) if body else None))
        return queue.pop(0)

    client = fabric.FabricClient(
        _Credential(), transport=transport, sleep=sleeps.append, **extra
    )
    return client, calls, sleeps


def test_429_is_retried_with_retry_after() -> None:
    client, calls, sleeps = _client(
        _response(429, retry_after="7"), _response(200, {"ok": 1})
    )
    assert client.get("workspaces") == {"ok": 1}
    assert sleeps == [7.0]
    assert calls[0][1] == "https://api.fabric.microsoft.com/v1/workspaces"


def test_throttling_gives_up() -> None:
    client, calls, _ = _client(*[_response(429)] * 3, max_retries=2)
    with pytest.raises(cli.CliError, match="throttling"):
        client.get("x")
    assert len(calls) == 3


def test_long_running_operation_returns_the_result() -> None:
    operation = "https://api.fabric.microsoft.com/v1/operations/op1"
    client, calls, sleeps = _client(
        _response(202, location=operation, retry_after="2"),
        _response(200, {"status": "Running"}, retry_after="3"),
        _response(200, {"status": "Succeeded"}),
        _response(200, {"id": "new"}),
    )
    assert client.post("workspaces/w/items", {"a": 1}) == {"id": "new"}
    assert calls[-1][1] == operation + "/result" and sleeps == [2.0, 3.0]


def test_operation_without_a_result_and_failure() -> None:
    client, calls, _ = _client(
        _response(202, x_ms_operation_id="op2"),
        _response(200, {"status": "Succeeded"}),
        _response(400, {}),
    )
    assert client.post("x", {}) == {"status": "Succeeded"}
    assert calls[1][1].endswith("/operations/op2")
    client, _, _ = _client(
        _response(202, x_ms_operation_id="op3"),
        _response(200, {"status": "Failed", "error": "boom"}),
    )
    with pytest.raises(cli.CliError, match="boom"):
        client.post("x", {})


def test_operation_wait_is_bounded() -> None:
    ticks = iter(range(0, 1000, 4))
    client, _, _ = _client(
        _response(202, x_ms_operation_id="op"),
        *[_response(200, {"status": "Running"})] * 10,
        clock=lambda: next(ticks),
        timeout_seconds=20,
    )
    with pytest.raises(cli.CliError, match="did not finish"):
        client.post("x", {})
    client, _, _ = _client(_response(202))
    with pytest.raises(cli.CliError, match="no operation URL"):
        client.post("x", {})


@pytest.mark.parametrize(
    "url",
    [
        "https://evil.example.com/x",
        "http://api.fabric.microsoft.com/v1/x",
        "https://fabric.microsoft.com.evil.example/x",
    ],
)
def test_token_is_only_sent_to_fabric(url: str) -> None:
    client, calls, _ = _client()
    with pytest.raises(cli.CliError, match="Refusing"):
        client.get(url)
    assert not calls


def test_errors_and_pagination() -> None:
    client, _, _ = _client(_response(404, {"errorCode": "ItemNotFound"}))
    with pytest.raises(cli.CliError, match="404"):
        client.request("GET", "x")
    next_page = "https://api.fabric.microsoft.com/v1/x?t=2"
    client, _, _ = _client(
        _response(200, {"value": [1], "continuationUri": next_page}),
        _response(200, {"value": [2]}),
    )
    assert client.get_all("x") == [1, 2]
    with pytest.raises(cli.CliError, match="non-JSON"):
        fabric.Response(200, {}, b"<html>").json()
    assert fabric.Response(200).json() == {}


def test_warehouse_endpoint() -> None:
    reply = {"displayName": "wh", "properties": {"connectionString": "h.fabric"}}
    client, calls, _ = _client(_response(200, reply))
    assert client.warehouse_endpoint(GUID, GUID) == ("h.fabric", "wh")
    assert calls[0][1].endswith(f"workspaces/{GUID}/warehouses/{GUID}")
    client, _, _ = _client(_response(200, {"displayName": "wh"}))
    with pytest.raises(cli.CliError):
        client.warehouse_endpoint(GUID, GUID)
    with pytest.raises(cli.CliError, match="GUID"):
        client.warehouse_endpoint("my-workspace", GUID)
    assert fabric.require_guid(GUID, "id") == GUID


def test_get_token() -> None:
    assert fabric.get_token("s", _Credential()) == "tok:s"

    def fail(_scope: str) -> None:
        raise RuntimeError("no login")

    with pytest.raises(cli.CliError, match="sign in"):
        fabric.get_token("s", SimpleNamespace(get_token=fail))


def test_get_token_without_the_sdk(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(sys.modules, "azure.identity", None)
    with pytest.raises(cli.CliError, match="azure-identity"):
        fabric.get_token("s")


def test_connect_warehouse(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: dict[str, Any] = {}

    def connect(text: str, attrs_before: dict[int, bytes]) -> str:
        seen.update(text=text, attrs=attrs_before)
        return "connection"

    monkeypatch.setitem(sys.modules, "pyodbc", SimpleNamespace(connect=connect))
    result = fabric.connect_warehouse("a.fabric.com", "w}h", credential=_Credential())
    assert result == "connection"
    assert "Database={w}}h};Encrypt=yes" in seen["text"]
    packed = seen["attrs"][1256]
    assert int.from_bytes(packed[:4], "little") == len(packed) - 4
    with pytest.raises(cli.CliError, match="host name"):
        fabric.connect_warehouse("a;UID=x", "w")


def test_definition_part() -> None:
    part = fabric.definition_part("pipeline-content.json", {"a": 1})
    assert part["payloadType"] == "InlineBase64"
    assert json.loads(base64.b64decode(part["payload"])) == {"a": 1}
    assert base64.b64decode(fabric.definition_part("p", "x")["payload"]) == b"x"


def test_create_is_a_dry_run_unless_apply(tmp_path: Path) -> None:
    parser = argparse.ArgumentParser()
    fabric.add_apply_option(parser)
    assert parser.parse_args([]).apply is False
    client, calls, _ = _client(_response(201, {"id": "1"}))
    path = tmp_path / "request.json"
    dry = fabric.submit_create("workspaces/w/items", {"n": 1}, path, client=client)
    assert not dry.sent and not calls
    assert json.loads(path.read_text(encoding="utf-8")) == {
        "method": "POST",
        "url": "https://api.fabric.microsoft.com/v1/workspaces/w/items",
        "body": {"n": 1},
    }
    sent = fabric.submit_create(
        "workspaces/w/items", {"n": 1}, path, apply=True, client=client
    )
    assert sent.sent and sent.response == {"id": "1"} and calls[0][0] == "POST"
