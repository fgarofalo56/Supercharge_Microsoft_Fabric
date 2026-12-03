"""Tests for the claims "Act from the report" platform showcase (item 20A).

All data is synthetic. Not an official U.S. Department of Veterans Affairs
system and not endorsed by VA.
"""

from __future__ import annotations

import base64
import importlib.util
import json
import re
import sys
import types
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.va_platform.claims_actions import bi, seed, udf_definition

APP = REPO_ROOT / "scripts" / "va_platform" / "claims_actions" / "function_app.py"
SCHEMA = REPO_ROOT / "scripts" / "va_platform" / "claims_actions" / "schema.sql"


# ------------------------------------------------------------------- seed
def test_worklist_is_deterministic() -> None:
    assert seed.build_worklist(42) == seed.build_worklist(42)
    assert seed.build_worklist(42) != seed.build_worklist(43)


def test_worklist_shape() -> None:
    rows = seed.build_worklist(42)
    assert len(rows) == seed.ROW_COUNT
    assert set(rows[0]) == set(seed.COLUMNS)
    assert len({r["claim_id"] for r in rows}) == len(rows)
    assert all(r["veteran_ref"].startswith("VREF-") for r in rows)
    assert all(r["days_pending"] > 0 for r in rows)
    # oldest first, so the worklist reads as "oldest pending disability claims"
    days = [r["days_pending"] for r in rows]
    assert days == sorted(days, reverse=True)


def test_backlog_skew_favours_ravenhaven_and_maplevale() -> None:
    rows = seed.build_worklist(42)
    shares = seed.backlog_share(rows)
    heavy = sum(v for k, v in shares.items() if k.startswith(seed.HEAVY_PREFIXES))
    assert heavy > 0.6
    top_two = sorted(shares, key=shares.get, reverse=True)[:2]
    assert all(name.startswith(seed.HEAVY_PREFIXES) for name in top_two)


def test_worklist_uses_generator_centers() -> None:
    names = {c["center_name"] for c in seed.load_centers(42)}
    assert {r["center_name"] for r in seed.build_worklist(42)} <= names
    assert any(n.startswith("Ravenhaven") for n in names)


def test_insert_is_parameterized() -> None:
    assert seed.INSERT_SQL.count("?") == len(seed.COLUMNS)
    assert "{" not in seed.INSERT_SQL


# ------------------------------------------------------------ schema.sql
def test_schema_has_tables_and_view() -> None:
    sql = SCHEMA.read_text(encoding="utf-8")
    for needle in ("dbo.claim_worklist", "dbo.claim_actions", "dbo.v_worklist"):
        assert needle in sql
    assert "'escalate', 'reassign', 'note'" in sql
    assert "SYSUTCDATETIME()" in sql
    assert "IDENTITY" in sql


# ----------------------------------------------------------- function_app
class _ThrownError(Exception):
    pass


class _FakeCursor:
    def __init__(self, db: _FakeDb) -> None:
        self.db = db

    def execute(self, sql: str, params: tuple = ()) -> None:
        self.db.statements.append((sql, params))
        self.db.last = sql

    def fetchone(self):
        sql = self.db.last
        if "FROM dbo.claim_worklist WHERE claim_id" in sql:
            return (1,) if self.db.claim_exists else None
        if "network_id FROM dbo.claim_worklist WHERE center_name" in sql:
            return ("Network 09",) if self.db.center_exists else None
        return None

    def close(self) -> None:
        pass


class _FakeDb:
    def __init__(self, claim_exists=True, center_exists=True, fail=False) -> None:
        self.statements: list[tuple[str, tuple]] = []
        self.claim_exists = claim_exists
        self.center_exists = center_exists
        self.fail = fail
        self.last = ""
        self.commits = 0

    def connect(self):
        if self.fail:
            raise RuntimeError("db offline")
        return self

    def cursor(self):
        return _FakeCursor(self)

    def commit(self) -> None:
        self.commits += 1

    def close(self) -> None:
        pass


class _Ctx:
    executing_user = {"PreferredUsername": "supervisor@example.org"}


@pytest.fixture()
def app(monkeypatch: pytest.MonkeyPatch):
    """Import function_app.py against a stubbed ``fabric.functions`` module."""

    class UserDataFunctions:
        def function(self):
            return lambda func: func

        def connection(self, **_kw):
            return lambda func: func

        def context(self, **_kw):
            return lambda func: func

    fn = types.ModuleType("fabric.functions")
    fn.UserDataFunctions = UserDataFunctions
    fn.UserThrownError = _ThrownError
    fn.FabricSqlConnection = object
    fn.UserDataFunctionContext = object
    pkg = types.ModuleType("fabric")
    pkg.functions = fn
    monkeypatch.setitem(sys.modules, "fabric", pkg)
    monkeypatch.setitem(sys.modules, "fabric.functions", fn)
    spec = importlib.util.spec_from_file_location("va_claims_function_app", APP)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_escalate_happy_path(app) -> None:
    db = _FakeDb()
    msg = app.escalateClaim(db, _Ctx(), "clm-100001", "Veteran is terminally ill")
    assert "CLM-100001" in msg and "escalated" in msg
    assert db.commits == 1
    insert = next(s for s in db.statements if s[0].startswith("INSERT"))
    assert insert[1] == (
        "CLM-100001",
        "Veteran is terminally ill",
        "supervisor@example.org",
    )


@pytest.mark.parametrize(
    "bad", ["", "   ", "123", "CLM-1", "CLM-100001; DROP TABLE x", None]
)
def test_claim_id_validated(app, bad) -> None:
    with pytest.raises(_ThrownError):
        app.escalateClaim(_FakeDb(), _Ctx(), bad, "reason")
    with pytest.raises(_ThrownError):
        app.addNote(_FakeDb(), _Ctx(), bad, "note")


def test_required_and_length_checks(app) -> None:
    with pytest.raises(_ThrownError):
        app.escalateClaim(_FakeDb(), _Ctx(), "CLM-100001", "  ")
    with pytest.raises(_ThrownError):
        app.addNote(_FakeDb(), _Ctx(), "CLM-100001", "x" * 501)
    with pytest.raises(_ThrownError):
        app.reassignClaim(_FakeDb(), _Ctx(), "CLM-100001", "", "note")


def test_unknown_claim_and_center(app) -> None:
    with pytest.raises(_ThrownError):
        app.escalateClaim(_FakeDb(claim_exists=False), _Ctx(), "CLM-100001", "why")
    with pytest.raises(_ThrownError):
        app.reassignClaim(
            _FakeDb(center_exists=False), _Ctx(), "CLM-100001", "Nowhere", ""
        )


def test_reassign_happy_path(app) -> None:
    db = _FakeDb()
    msg = app.reassignClaim(
        db, _Ctx(), "CLM-100001", "Oakford Regional Processing Center", ""
    )
    assert "reassigned to Oakford" in msg
    update = next(s for s in db.statements if s[0].startswith("UPDATE"))
    assert update[1][0] == "Oakford Regional Processing Center"
    assert update[1][-1] == "CLM-100001"


def test_database_failure_gives_friendly_message(app) -> None:
    for call in (
        lambda: app.escalateClaim(_FakeDb(fail=True), _Ctx(), "CLM-100001", "why"),
        lambda: app.reassignClaim(
            _FakeDb(fail=True), _Ctx(), "CLM-100001", "Oakford", "n"
        ),
        lambda: app.addNote(_FakeDb(fail=True), _Ctx(), "CLM-100001", "n"),
    ):
        out = call()
        assert isinstance(out, str) and "try again" in out and "db offline" not in out


def test_sql_is_parameterized_only() -> None:
    """No f-strings, concatenation or % formatting reaches cursor.execute."""
    import ast

    tree = ast.parse(APP.read_text(encoding="utf-8"))
    executes = [
        n
        for n in ast.walk(tree)
        if isinstance(n, ast.Call)
        and isinstance(n.func, ast.Attribute)
        and n.func.attr == "execute"
    ]
    assert len(executes) >= 8
    for call in executes:
        first = call.args[0]
        assert isinstance(first, (ast.Constant, ast.JoinedStr)) is True
        assert not isinstance(first, ast.JoinedStr), "f-string SQL"
        parts = ast.walk(first)
        assert not any(
            isinstance(p, ast.BinOp) and isinstance(p.op, ast.Mod) for p in parts
        )
        assert len(call.args) == 2, "values must be passed as parameters"


# --------------------------------------------------------- UDF definition
def test_udf_definition_matches_source() -> None:
    source = APP.read_text(encoding="utf-8")
    funcs = udf_definition.parse_functions(source)
    assert [f["name"] for f in funcs] == ["escalateClaim", "reassignClaim", "addNote"]
    by = {f["name"]: f for f in funcs}
    assert [p["name"] for p in by["reassignClaim"]["params"]] == [
        "claimId",
        "targetCenter",
        "note",
    ]
    assert all(p["dataType"] == "str" for f in funcs for p in f["params"])
    assert all(f["returns"] == "str" for f in funcs)
    assert udf_definition.connection_aliases(funcs) == {"vaclaimsops"}

    parts = udf_definition.build_parts(source, "WS", "DB", "vaclaimsops")
    assert set(parts) == {
        "definition.json",
        "function_app.py",
        "resources/functions.json",
    }
    definition = json.loads(parts["definition.json"])
    assert definition["runtime"] == "PYTHON"
    assert definition["connectedDataSources"] == [
        {
            "alias": "vaclaimsops",
            "artifactId": "DB",
            "artifactType": "SqlDbNative",
            "workspaceId": "WS",
        }
    ]
    meta = json.loads(parts["resources/functions.json"])["functionsMetadata"]
    kinds = {b["type"] for m in meta for b in m["bindings"]}
    assert kinds == {"HttpTrigger", "FabricItem", "UserDataFunctionContext"}


# ------------------------------------------------------------- model / report
def test_model_and_report_files() -> None:
    files = bi.build_model_files({"id": "EP", "connectionString": "host.example"})
    assert "definition/tables/claim_worklist.tmdl" in files
    assert "definition/tables/claim_actions.tmdl" in files
    worklist = files["definition/tables/claim_worklist.tmdl"]
    for name in ("Open Claims", "Over 125 Days"):
        assert f"measure '{name}'" in worklist
    actions = files["definition/tables/claim_actions.tmdl"]
    for name in ("Escalated Today", "Actions Today"):
        assert f"measure '{name}'" in actions
    assert "mode: directLake" in worklist

    report = bi.build_report_files("MODELID")
    visuals = [p for p in report if p.endswith("visual.json")]
    assert len(visuals) == 8  # title, disclaimer, 4 cards, bar, worklist
    blob = " ".join(report.values())
    assert "Not an official U.S. Department of Veterans Affairs system" in blob
    assert (
        json.loads(report["definition.pbir"])["datasetReference"]["byConnection"][
            "pbiModelDatabaseName"
        ]
        == "MODELID"
    )


# ------------------------------------------------------------------ dry run
def test_dry_run_makes_no_network_call(monkeypatch: pytest.MonkeyPatch, capsys) -> None:
    from scripts.demo_deploy import fabric as f
    from scripts.va_platform import deploy_claims_actions as deploy

    def boom(*_a, **_k):
        raise AssertionError("network call in dry run")

    for name in (
        "call",
        "lro",
        "token",
        "find",
        "find_workspace",
        "items",
        "az_json",
        "_request",
    ):
        monkeypatch.setattr(f, name, boom)
    assert deploy.main([]) == 0
    out = capsys.readouterr().out
    assert "DRY RUN" in out and "[dry-run] POST" in out
    assert "Not an official U.S. Department of Veterans Affairs system" in out
    assert "btn_escalate" in out  # the report is generated with its buttons
    for pattern in (r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}",):
        assert not re.search(pattern, out), "ids must never be printed or stored"


def test_batches_split_on_go() -> None:
    from scripts.va_platform import deploy_claims_actions as deploy

    batches = deploy.split_batches(SCHEMA.read_text(encoding="utf-8"))
    assert len(batches) == 3
    assert all("\nGO" not in b for b in batches)


def test_payload_summary_hides_base64() -> None:
    from scripts.va_platform import _common as c

    body = {
        "definition": {
            "parts": [{"path": "a", "payload": base64.b64encode(b"x" * 99).decode()}]
        }
    }
    assert "<base64" in json.dumps(c.summarize_body(body))


def test_report_action_panel_buttons() -> None:
    files = bi.build_report_files("MODELID", ("WSID", "UDFID"))
    vis = {
        k.split("/")[-2]: json.loads(v)
        for k, v in files.items()
        if k.endswith("/visual.json")
    }
    slicers = {n for n, v in vis.items() if v["visual"]["visualType"] == "textSlicer"}
    assert slicers == {"in_reason", "in_center"}
    buttons = {
        n: v for n, v in vis.items() if v["visual"]["visualType"] == "actionButton"
    }
    assert set(buttons) == {"btn_escalate", "btn_note", "btn_reassign"}
    for btn in buttons.values():
        link = btn["visual"]["visualContainerObjects"]["visualLink"][0]["properties"]
        assert link["type"]["expr"]["Literal"]["Value"] == "'DataFunction'"
        ref = link["dataFunction"]["byReference"]
        assert ref["itemId"]["expr"]["Literal"]["Value"] == "'UDFID'"
        params = link["dataFunction"]["metadata"]["dataFunction"]["parameters"]
        claim = next(p for p in params if p["name"] == "claimId")
        assert claim["value"]["expr"]["Measure"]["Property"] == "Selected Claim"
        for p in params:
            if p["type"] == "SlicerParameter":
                assert p["slicer"] in slicers
    for v in vis.values():  # every visual keeps a 16 px side margin
        pos = v["position"]
        assert pos["x"] >= 16 and pos["x"] + pos["width"] <= 1264
        assert pos["y"] + pos["height"] <= 720
