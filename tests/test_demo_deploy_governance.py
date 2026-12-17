"""governance.py: config, plan (no calls), apply/restore against a fake Fabric API."""

from __future__ import annotations

import copy
import json
import socket
import subprocess
import urllib.request
from typing import TYPE_CHECKING, Any

import pytest

from scripts.demo_deploy import fabric as f
from scripts.demo_deploy import governance as gov
from scripts.demo_deploy import manifest
from scripts.demo_deploy.manifest import ManifestError, UseCase

if TYPE_CHECKING:
    from pathlib import Path

ZERO = "00000000-0000-0000-0000-000000000000"
WS = "00000000-0000-0000-0000-0000000000a1"
SQL = {"connectionString": "example.invalid", "id": "sql-id"}
COLUMNS = {
    "gold_a": [("key_id", "varchar"), ("secret_note", "varchar"), ("total", "bigint")],
    "gold_b": [("period", "varchar"), ("count", "bigint")],
}


def raw_manifest(**extra: Any) -> dict[str, Any]:
    raw: dict[str, Any] = {
        "id": "demo-gov",
        "title": "Governance Fixture",
        "description": "Fixture use case.",
        "generators": [{"key": "k", "records": 10}],
        "uploads": [{"source": "a.parquet", "target": "Files/output/a.parquet"}],
        "notebooks": {
            "bronze": ["notebooks/bronze/b.py"],
            "silver": ["notebooks/silver/s.py"],
            "gold": ["notebooks/gold/g.py"],
        },
        "gold_tables": ["gold_a", "gold_b"],
        "measures": [
            {"name": "Total", "table": "gold_a", "expression": "SUM(gold_a[total])"}
        ],
        "dax_smoke": 'EVALUATE ROW("x", [Total])',
        "agent": {
            "instructions": "x",
            "fewshots": [{"question": f"q{i}", "query": "SELECT 1"} for i in range(3)],
        },
    }
    raw.update(extra)
    return raw


def make_uc(governance: dict[str, Any] | None = None, **extra: Any) -> UseCase:
    if governance is not None:
        extra["governance"] = governance
    return manifest.parse(raw_manifest(**extra), "fixture")


RESTRICTED = {"restricted_columns": {"gold_a": ["secret_note"]}, "tags": ["fixture"]}


# ---------------------------------------------------------------- scanner stub
STUB = """
from dataclasses import dataclass, field

@dataclass
class Finding:
    table: str
    column: str
    kind: str
    detail: str

@dataclass
class ScanResult:
    ok: bool
    findings: list = field(default_factory=list)

def scan(tmdl_files):
    found = []
    for path, text in tmdl_files.items():
        if "secret_note" in text and path.startswith("definition/tables/"):
            found.append(Finding(path, "secret_note", "sensitive-name", "stub"))
    return ScanResult(not found, found)
"""


@pytest.fixture
def scanner(tmp_path: Path) -> Path:
    p = tmp_path / "exposure_scanner.py"
    p.write_text(STUB, encoding="utf-8")
    return p


# --------------------------------------------------------------- config tests
def test_tag_limits() -> None:
    with pytest.raises(ManifestError, match="limit of 10"):
        make_uc({"tags": [f"t{i}" for i in range(11)]})
    with pytest.raises(ManifestError, match="limit 40"):
        make_uc({"tags": ["x" * 41]})
    make_uc({"tags": ["x" * 40]})
    # 2 default tags + 9 of its own exceed the 10 once resolved
    uc = make_uc({"tags": [f"t{i}" for i in range(9)]})
    with pytest.raises(ManifestError, match="limit 10"):
        gov.resolve(uc)


@pytest.mark.parametrize("uc_id", manifest.list_ids())
def test_defaults_cover_every_use_case(uc_id: str) -> None:
    cfg = gov.resolve(manifest.load_by_id(uc_id))
    assert cfg.tags and len(cfg.tags) <= 10
    assert all(len(t) <= 40 for t in cfg.tags)
    assert cfg.label and cfg.endorsement in ("none", "promoted", "certified")
    assert "synthetic-data" in cfg.tags


def test_resolution_order_and_tag_union() -> None:
    uc = make_uc({"tags": ["own"], "label": "Internal", "endorsement": "none"})
    cfg = gov.resolve(uc)
    assert cfg.tags == ["synthetic-data", "demo", "own"]
    assert (cfg.label, cfg.endorsement) == ("Internal", "none")


def test_central_file_rejects_manifest_only_keys(tmp_path: Path) -> None:
    bad = tmp_path / "d.yaml"
    bad.write_text(
        "defaults:\n  tags: [a]\n  label: L\n  endorsement: none\n  roles: []\n",
        encoding="utf-8",
    )
    with pytest.raises(ManifestError, match="unknown keys"):
        gov.resolve(make_uc(), bad)


def test_reader_role_is_an_allow_list() -> None:
    uc = make_uc({**RESTRICTED, "restricted_tables": ["gold_b"]})
    roles = gov.effective_roles(uc, gov.resolve(uc))
    assert [r.name for r in roles] == ["Reader"]
    assert roles[0].tables == ["gold_a"]
    assert roles[0].hidden_columns == {"gold_a": ["secret_note"]}


# --------------------------------------------------------------------- plan
def _block_network(monkeypatch: pytest.MonkeyPatch) -> None:
    def boom(*_a: Any, **_k: Any) -> Any:
        raise AssertionError("network/subprocess/token call during plan")

    monkeypatch.setattr(socket.socket, "connect", boom)
    monkeypatch.setattr(socket, "create_connection", boom)
    monkeypatch.setattr(subprocess, "run", boom)
    monkeypatch.setattr(subprocess, "Popen", boom)
    monkeypatch.setattr(urllib.request, "urlopen", boom)
    monkeypatch.setattr(f, "token", boom)
    monkeypatch.setattr(f, "call", boom)


def test_plan_makes_no_calls(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _block_network(monkeypatch)
    monkeypatch.delenv(gov.ENV_LABEL_IDS, raising=False)
    uc = make_uc(RESTRICTED)
    assert gov.plan(uc, local=gov.LocalConfig()) == 0
    out = capsys.readouterr().out
    assert "[dry-run] PATCH" in out and "[dry-run] PUT" in out
    assert "bulkSetLabels" in out and "Fabric administrator" in out
    assert "DefaultReader" in out
    assert "<workspace-id>" in out
    assert "not configured" in out


def test_plan_never_prints_configured_ids(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _block_network(monkeypatch)
    local = gov.LocalConfig(
        label_ids={"General \\ Anyone (unrestricted)": ZERO}, tag_ids={"demo": ZERO}
    )
    gov.plan(make_uc(), local=local)
    assert ZERO not in capsys.readouterr().out


def test_plan_all_real_use_cases_offline(monkeypatch: pytest.MonkeyPatch) -> None:
    _block_network(monkeypatch)
    for uc_id in manifest.list_ids():
        assert gov.plan(manifest.load_by_id(uc_id), local=gov.LocalConfig()) == 0


def test_public_plan_fails_closed_without_scanner(
    capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    uc = make_uc({"public_shareable": True})
    rc = gov.plan(uc, local=gov.LocalConfig(), scanner_path=tmp_path / "missing.py")
    out = capsys.readouterr().out
    assert rc == 1
    assert "fail closed" in out and "FAIL" in out


def test_public_plan_passes_and_says_what_it_did_not_see(
    capsys: pytest.CaptureFixture[str], scanner: Path
) -> None:
    uc = make_uc({"public_shareable": True})
    assert gov.plan(uc, local=gov.LocalConfig(), scanner_path=scanner) == 0
    out = capsys.readouterr().out
    assert "declared model" in out and "NOT SEEN" in out and "re-scan" in out


def test_public_plan_fails_when_scanner_finds_declared_column(
    capsys: pytest.CaptureFixture[str], scanner: Path
) -> None:
    raw = raw_manifest(
        governance={"public_shareable": True},
        relationships=[
            {
                "from_table": "gold_a",
                "from_column": "secret_note",
                "to_table": "gold_b",
                "to_column": "period",
            }
        ],
    )
    uc = manifest.parse(raw, "fixture")
    assert gov.plan(uc, local=gov.LocalConfig(), scanner_path=scanner) == 1
    assert "finding:" in capsys.readouterr().out


def test_scanner_loaded_by_path_and_registered(scanner: Path) -> None:
    import sys

    mod = gov.load_scanner(scanner)
    assert sys.modules["exposure_scanner"] is mod
    ok, findings = gov.run_scan(
        {"definition/tables/x.tmdl": "column secret_note"}, scanner
    )
    assert not ok and findings


# ---------------------------------------------------------------- fake Fabric
class FakeFabric:
    def __init__(self) -> None:
        self.items: list[dict[str, Any]] = [
            {
                "id": f"item-{n}",
                "displayName": n,
                "type": t,
                "description": "",
                "tags": [],
            }
            for n, t in (
                ("demo-gov_model", "SemanticModel"),
                ("demo-gov_report", "Report"),
                ("demo-gov_data_agent", "DataAgent"),
                ("lh_gold", "Lakehouse"),
            )
        ]
        self.roles: list[dict[str, Any]] = [
            {"name": "DefaultReader", "decisionRules": [], "members": {}},
            {"name": "TeamOwnRole", "decisionRules": [{"x": 1}], "members": {}},
        ]
        self.tag_names = {
            "tag-1": "synthetic-data",
            "tag-2": "demo",
            "tag-3": "fixture",
        }
        self.log: list[tuple[str, str]] = []
        self.page_size = 2
        self.dry_run_status = 200
        self.dry_run_body: Any = {}
        self.roles_get_status = 200
        self.label_status = 200
        self.label_noop = False
        self.bare_label_reply = False
        self.throttle = 0
        self.before_first_write: Any = None

    def writes(self) -> list[tuple[str, str]]:
        return [(m, p) for m, p in self.log if m != "GET"]

    def call(
        self, method: str, path: str, body: Any = None, **_k: Any
    ) -> tuple[int, dict[str, str], Any]:
        if self.throttle > 0 and method == "GET":
            self.throttle -= 1
            return 429, {"Retry-After": "1"}, {}
        if method != "GET" and not self.writes() and self.before_first_write:
            self.before_first_write()
        self.log.append((method, path))
        if path == "workspaces":
            return (
                200,
                {},
                {"value": [{"displayName": "UC - Governance Fixture", "id": WS}]},
            )
        if path == f"workspaces/{WS}/items":
            return 200, {}, {"value": copy.deepcopy(self.items)}
        if path == "admin/items/bulkSetLabels":
            n = len(body["items"])
            if self.label_status == 200 and not self.label_noop:
                for it in body["items"]:
                    for item in self.items:
                        if item["id"] == it["id"]:
                            item["sensitivityLabel"] = {"id": body["labelId"]}
            if self.bare_label_reply and self.label_status == 200:
                return 200, {}, {}
            return (
                self.label_status,
                {},
                {"itemsResults": [{"status": "Succeeded"}] * n},
            )
        base = f"workspaces/{WS}/items/"
        rest = path[len(base) :] if path.startswith(base) else ""
        iid, _, tail = rest.partition("/")
        item = next((i for i in self.items if i["id"] == iid), None)
        if tail.startswith("dataAccessRoles"):
            return self._roles(method, tail, body)
        if item is None:
            return 404, {}, {}
        if method == "GET" and not tail:
            return 200, {}, copy.deepcopy(item)
        if method == "PATCH":
            item["description"] = body["description"]
            return 200, {}, {}
        if tail == "applyTags":
            for t in body["tags"]:
                if t not in {x["id"] for x in item["tags"]}:
                    item["tags"].append({"id": t, "displayName": self.tag_names[t]})
            return 200, {}, {}
        if tail == "unapplyTags":
            item["tags"] = [x for x in item["tags"] if x["id"] not in body["tags"]]
            return 200, {}, {}
        return 404, {}, {}

    def _roles(
        self, method: str, tail: str, body: Any
    ) -> tuple[int, dict[str, str], Any]:
        if method == "GET":
            if self.roles_get_status != 200:
                return self.roles_get_status, {}, {}
            start = (
                int(tail.split("continuationToken=")[1])
                if "continuationToken=" in tail
                else 0
            )
            page = self.roles[start : start + self.page_size]
            res: dict[str, Any] = {
                "value": [{**r, "id": r["name"] + "-id"} for r in page]
            }
            if start + self.page_size < len(self.roles):
                res["continuationToken"] = str(start + self.page_size)
            return 200, {"ETag": "etag-1"}, res
        if "dryRun=true" in tail:
            return self.dry_run_status, {}, self.dry_run_body
        self.roles = copy.deepcopy(body["value"])
        return 200, {}, {}


@pytest.fixture
def fake(monkeypatch: pytest.MonkeyPatch) -> FakeFabric:
    ff = FakeFabric()
    monkeypatch.setattr(f, "call", ff.call)
    monkeypatch.setattr(gov, "_sleep", lambda _s: None)
    monkeypatch.delenv(gov.ENV_LABEL_IDS, raising=False)
    monkeypatch.delenv(gov.ENV_TAG_IDS, raising=False)
    return ff


def fetch_ok(
    _ws: str, _uc: UseCase
) -> tuple[dict[str, str], dict[str, list[tuple[str, str]]]]:
    return SQL, COLUMNS


FULL_LOCAL = gov.LocalConfig(
    label_ids={"General \\ Anyone (unrestricted)": ZERO},
    tag_ids={"synthetic-data": "tag-1", "demo": "tag-2", "fixture": "tag-3"},
)


def run_apply(
    uc: UseCase, snapdir: Path, local: gov.LocalConfig = FULL_LOCAL, **kw: Any
) -> int:
    return gov.apply(uc, local=local, snapdir=snapdir, fetch=fetch_ok, **kw)


# ------------------------------------------------------------------- apply
def test_apply_end_to_end_and_foreign_roles_survive(
    fake: FakeFabric, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    uc = make_uc(RESTRICTED)
    snaps = tmp_path / "snaps"
    seen: list[int] = []
    fake.before_first_write = lambda: seen.append(len(list(snaps.glob("*.json"))))
    assert run_apply(uc, snaps) == 0
    assert seen == [1], "the snapshot must exist before the first write"
    assert all(i["description"] for i in fake.items)
    for i in fake.items:
        want = {"tag-1", "tag-2"} | ({"tag-3"} if i["type"] != "Lakehouse" else set())
        assert {t["id"] for t in i["tags"]} == want
    names = {r["name"] for r in fake.roles}
    assert {"DefaultReader", "TeamOwnRole"} <= names
    ours = [r for r in fake.roles if r["name"].startswith(gov.ROLE_PREFIX)]
    assert len(ours) == 1
    cols = ours[0]["decisionRules"][0]["constraints"]["columns"][0]["columnNames"]
    assert cols == ["key_id", "total"]
    assert ZERO not in capsys.readouterr().out
    assert any(p.endswith("dataAccessRoles?dryRun=true") for _, p in fake.log)


def test_roles_read_every_page(fake: FakeFabric, tmp_path: Path) -> None:
    fake.roles += [
        {"name": f"Extra{i}", "decisionRules": [], "members": {}} for i in range(5)
    ]
    assert run_apply(make_uc(RESTRICTED), tmp_path) == 0
    assert {f"Extra{i}" for i in range(5)} <= {r["name"] for r in fake.roles}


def test_missing_label_and_tag_ids_are_reported_not_applied(
    fake: FakeFabric, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    rc = run_apply(make_uc(), tmp_path, local=gov.LocalConfig())
    out = capsys.readouterr().out
    assert rc == gov.EXIT_NOT_APPLIED
    assert "[not-applied] sensitivity label" in out
    assert "[not-applied] tags" in out
    assert "[ok] descriptions" in out
    assert not any("bulkSetLabels" in p for _, p in fake.log)


def test_roles_read_failure_never_puts(
    fake: FakeFabric, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    fake.roles_get_status = 500
    rc = run_apply(make_uc(RESTRICTED), tmp_path)
    assert rc == gov.EXIT_FAILED
    assert not any(m == "PUT" for m, _ in fake.log)
    assert "[failed] onelake roles" in capsys.readouterr().out


def test_name_clash_with_a_role_we_did_not_create(
    fake: FakeFabric, tmp_path: Path
) -> None:
    uc = make_uc(RESTRICTED)
    name = gov.role_name(uc.id, gov.READER_ROLE)
    fake.roles.append(
        {"name": name, "decisionRules": [{"hand": "made"}], "members": {}}
    )
    assert run_apply(uc, tmp_path) == gov.EXIT_FAILED
    assert not any(m == "PUT" for m, _ in fake.log)
    assert any(
        r["name"] == name and r["decisionRules"] == [{"hand": "made"}]
        for r in fake.roles
    )


def test_reapply_is_idempotent_and_recognises_our_roles(
    fake: FakeFabric, tmp_path: Path
) -> None:
    uc = make_uc(RESTRICTED)
    assert run_apply(uc, tmp_path) == 0
    assert run_apply(uc, tmp_path) == 0
    assert len(list(tmp_path.glob("*.json"))) == 2
    assert sum(r["name"].startswith(gov.ROLE_PREFIX) for r in fake.roles) == 1


def test_dry_run_precheck_rule() -> None:
    assert gov.precheck_skippable(404, {})
    assert gov.precheck_skippable(405, {})
    assert gov.precheck_skippable(
        400, {"message": "Query parameter dryRun is not supported"}
    )
    assert not gov.precheck_skippable(
        400, {"errorCode": "InvalidRole", "message": "bad path"}
    )
    assert not gov.precheck_skippable(403, {})
    assert not gov.precheck_skippable(500, {})


def test_real_validation_error_on_precheck_blocks_the_put(
    fake: FakeFabric, tmp_path: Path
) -> None:
    fake.dry_run_status = 400
    fake.dry_run_body = {"errorCode": "InvalidRole", "message": "table path invalid"}
    assert run_apply(make_uc(RESTRICTED), tmp_path) == gov.EXIT_FAILED
    assert not any(m == "PUT" and "dryRun" not in p for m, p in fake.log)


def test_unsupported_precheck_is_skipped(fake: FakeFabric, tmp_path: Path) -> None:
    fake.dry_run_status = 404
    assert run_apply(make_uc(RESTRICTED), tmp_path) == 0


def test_retry_on_429(fake: FakeFabric, tmp_path: Path) -> None:
    fake.throttle = 2
    assert run_apply(make_uc(), tmp_path, ws=WS) == 0
    assert fake.throttle == 0


def test_label_needs_admin(
    fake: FakeFabric, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    fake.label_status = 403
    assert run_apply(make_uc(), tmp_path) == gov.EXIT_NOT_APPLIED
    assert "[not-applied] sensitivity label" in capsys.readouterr().out


def test_public_apply_fails_closed_before_any_write(
    fake: FakeFabric, tmp_path: Path, scanner: Path
) -> None:
    uc = make_uc({"public_shareable": True})
    assert run_apply(uc, tmp_path / "s", scanner_path=scanner) == gov.EXIT_FAILED
    assert fake.writes() == []
    assert not (tmp_path / "s").exists()


def test_public_apply_passes_with_clean_live_model(
    fake: FakeFabric, tmp_path: Path, scanner: Path
) -> None:
    clean = {"gold_a": [("key_id", "varchar")], "gold_b": [("period", "varchar")]}

    def fetch(_w: str, _u: UseCase) -> tuple[dict[str, str], Any]:
        return SQL, clean

    uc = make_uc({"public_shareable": True})
    assert (
        gov.apply(
            uc, local=FULL_LOCAL, snapdir=tmp_path, fetch=fetch, scanner_path=scanner
        )
        == 0
    )


def test_public_apply_fails_closed_when_columns_unreadable(
    fake: FakeFabric, tmp_path: Path, scanner: Path
) -> None:
    def fetch(_w: str, _u: UseCase) -> Any:
        raise RuntimeError("no endpoint")

    uc = make_uc({"public_shareable": True})
    rc = gov.apply(
        uc, local=FULL_LOCAL, snapdir=tmp_path, fetch=fetch, scanner_path=scanner
    )
    assert rc == gov.EXIT_FAILED and fake.writes() == []


# ------------------------------------------------------------------ restore
def test_restore_returns_state_and_keeps_foreign_roles(
    fake: FakeFabric, tmp_path: Path
) -> None:
    uc = make_uc(RESTRICTED)
    assert run_apply(uc, tmp_path) == 0
    fake.roles.append({"name": "AddedLater", "decisionRules": [], "members": {}})
    snap = next(tmp_path.glob("*.json"))
    assert gov.restore(uc, snap, gov.resolve(uc)) == 0
    names = {r["name"] for r in fake.roles}
    assert names == {"DefaultReader", "TeamOwnRole", "AddedLater"}
    assert all(i["description"] == "" and i["tags"] == [] for i in fake.items)


def test_restore_refuses_other_workspace_or_use_case(
    fake: FakeFabric, tmp_path: Path
) -> None:
    uc = make_uc(RESTRICTED)
    assert run_apply(uc, tmp_path) == 0
    snap = next(tmp_path.glob("*.json"))
    data = json.loads(snap.read_text(encoding="utf-8"))
    other = tmp_path / "other.json"
    other.write_text(
        json.dumps({**data, "workspace": {**data["workspace"], "id": "x"}}),
        encoding="utf-8",
    )
    assert gov.restore(uc, other, gov.resolve(uc)) == gov.EXIT_FAILED
    other.write_text(json.dumps({**data, "use_case": "someone-else"}), encoding="utf-8")
    assert gov.restore(uc, other, gov.resolve(uc)) == gov.EXIT_FAILED


def test_restore_dry_run_makes_no_calls(
    fake: FakeFabric, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    uc = make_uc(RESTRICTED)
    assert run_apply(uc, tmp_path) == 0
    snap = next(tmp_path.glob("*.json"))
    n = len(fake.log)
    assert gov.restore(uc, snap, gov.resolve(uc), dry_run=True) == 0
    assert len(fake.log) == n
    assert "[dry-run]" in capsys.readouterr().out


def test_snapshot_is_never_overwritten(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from datetime import datetime, timezone

    class Frozen(datetime):
        @classmethod
        def now(cls, tz: Any = None) -> Frozen:  # type: ignore[override]
            return cls(2026, 1, 1, tzinfo=timezone.utc)

    monkeypatch.setattr(gov, "datetime", Frozen)
    first = gov.write_snapshot(tmp_path, "uc", WS, {"a": 1})
    with pytest.raises(gov.GovernanceError, match="already exists"):
        gov.write_snapshot(tmp_path, "uc", WS, {"a": 2})
    assert json.loads(first.read_text(encoding="utf-8")) == {"a": 1}
    assert list(tmp_path.glob("*.tmp")) == []


def test_role_names_are_alphanumeric_and_marked() -> None:
    n = gov.role_name("va-some-case", "Reader")
    assert n.isalnum() and n[0].isalpha() and len(n) <= 128
    assert gov.has_our_marker(n, "va-some-case")
    assert not gov.has_our_marker(n, "other-case")


# ------------------------------------------------------- review-fix regressions
OTHER = "00000000-0000-0000-0000-0000000000b2"


def test_scan_tmdl_dir_must_exist_and_hold_tmdl(
    scanner: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    uc = make_uc()
    assert gov.scan(uc, tmp_path / "nope", scanner) == gov.EXIT_FAILED
    assert "not a directory" in capsys.readouterr().out
    (tmp_path / "empty").mkdir()
    (tmp_path / "empty" / "notes.txt").write_text("x", encoding="utf-8")
    assert gov.scan(uc, tmp_path / "empty", scanner) == gov.EXIT_FAILED
    assert "no *.tmdl" in capsys.readouterr().out
    (tmp_path / "ok").mkdir()
    (tmp_path / "ok" / "t.tmdl").write_text("column fine", encoding="utf-8")
    assert gov.scan(uc, tmp_path / "ok", scanner) == gov.EXIT_OK
    out = capsys.readouterr().out
    assert "PASS" in out and "partial" not in out


def test_snapshot_without_roles_does_not_make_roles_ours(
    fake: FakeFabric, tmp_path: Path
) -> None:
    uc = make_uc(RESTRICTED)
    name = gov.role_name(uc.id, gov.READER_ROLE)
    gov.write_snapshot(
        tmp_path, uc.id, WS, {"use_case": uc.id, "workspace": {"id": WS}, "roles": None}
    )
    fake.roles.append({"name": name, "decisionRules": [{"x": 2}], "members": {}})
    assert run_apply(uc, tmp_path) == gov.EXIT_FAILED
    assert not any(m == "PUT" for m, _ in fake.log)
    assert (
        gov.owned_names(gov.snapshot_files(tmp_path, uc.id, WS), fake.roles, uc.id)
        == set()
    )


def test_label_set_and_read_back(
    fake: FakeFabric, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run_apply(make_uc(), tmp_path) == 0
    out = capsys.readouterr().out
    assert "[ok] sensitivity label: 4 applied and read back" in out
    assert ZERO not in out
    assert all(i["sensitivityLabel"]["id"] == ZERO for i in fake.items)
    snap = json.loads(next(tmp_path.glob("*.json")).read_text(encoding="utf-8"))
    assert [i["label_id"] for i in snap["items"]] == [""] * 4


def test_label_read_back_decides_when_bulk_reply_is_bare_or_lies(
    fake: FakeFabric, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    fake.bare_label_reply = True
    assert run_apply(make_uc(), tmp_path / "a") == 0
    fake.label_noop = True
    for i in fake.items:
        i.pop("sensitivityLabel", None)
    assert run_apply(make_uc(), tmp_path / "b") == gov.EXIT_FAILED
    assert "[failed] sensitivity label: read-back mismatch" in capsys.readouterr().out


def test_existing_different_label_is_never_replaced(
    fake: FakeFabric,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake.items[0]["sensitivityLabel"] = {"id": OTHER}
    posted: list[Any] = []
    real = fake.call

    def spy(method: str, path: str, body: Any = None, **k: Any) -> Any:
        if path == "admin/items/bulkSetLabels":
            posted.append(body)
        return real(method, path, body, **k)

    monkeypatch.setattr(f, "call", spy)
    assert run_apply(make_uc(), tmp_path) == 0
    out = capsys.readouterr().out
    assert fake.items[0]["sensitivityLabel"]["id"] == OTHER
    assert [i["id"] for i in posted[0]["items"]] == [
        "item-demo-gov_report",
        "item-demo-gov_data_agent",
        "item-lh_gold",
    ]
    assert "3 applied and read back" in out
    assert "already labelled, left unchanged: ['demo-gov_model']" in out
    assert OTHER not in out and ZERO not in out
    snap = json.loads(next(tmp_path.glob("*.json")).read_text(encoding="utf-8"))
    assert snap["items"][0]["label_id"] == OTHER


def test_restore_warns_when_snapshot_is_not_the_earliest(
    fake: FakeFabric, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    uc = make_uc(RESTRICTED)
    assert run_apply(uc, tmp_path) == 0
    assert run_apply(uc, tmp_path) == 0
    first, second = sorted(tmp_path.glob("*.json"))
    capsys.readouterr()
    assert gov.restore(uc, second, gov.resolve(uc), dry_run=True) == 0
    out = capsys.readouterr().out
    assert "applied state, not the original" in out and first.name in out
    assert "NOT removed" in out and "demo-gov_model" in out
    assert gov.restore(uc, first, gov.resolve(uc), dry_run=True) == 0
    out = capsys.readouterr().out
    assert "applied state" not in out and "NOT removed" in out


def test_offline_gate_pass_is_labelled_partial(
    capsys: pytest.CaptureFixture[str], scanner: Path
) -> None:
    gov.print_gate(gov.offline_gate(make_uc({"public_shareable": True}), scanner))
    assert "PASS (partial: declared columns only)" in capsys.readouterr().out


def test_snapshot_is_fsynced_before_linking(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: list[str] = []
    real_link = gov.os.link
    monkeypatch.setattr(gov.os, "fsync", lambda _fd: calls.append("fsync"))
    monkeypatch.setattr(
        gov.os, "link", lambda a, b: (calls.append("link"), real_link(a, b))[1]
    )
    gov.write_snapshot(tmp_path, "uc", WS, {"a": 1})
    assert calls == ["fsync", "link"]


# ------------------------------------------------------------------ label names
def test_label_path_spellings_are_one_label() -> None:
    want = "General \\ Anyone (unrestricted)"
    for spelling in (
        "General/Anyone (unrestricted)",
        "General\\Anyone (unrestricted)",
        "  General \\  Anyone (unrestricted) ",
    ):
        assert manifest.parse_label(spelling, "t") == want
        assert gov.LocalConfig(label_ids={spelling: ZERO}).label_id(want) == ZERO
    for bad in ("General/", "/Anyone", " / "):
        with pytest.raises(manifest.ManifestError):
            manifest.parse_label(bad, "t")


def test_label_id_is_never_borrowed_from_another_label(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv(gov.ENV_LABEL_IDS, json.dumps({"Public": ZERO}))
    local = gov.load_local(tmp_path / "absent.yaml")
    assert local.label_id("Public") == ZERO
    assert local.label_id("Confidential \\ Anyone (unrestricted)") is None
    monkeypatch.setenv(gov.ENV_LABEL_IDS, ZERO)
    with pytest.raises(gov.GovernanceError):
        gov.load_local(tmp_path / "absent.yaml")


def test_committed_labels_are_not_default_parent_labels() -> None:
    """Parents in Microsoft's default label set cannot be applied to an item."""
    parents = {"General", "Confidential", "Highly Confidential"}
    for uc_id in manifest.list_ids():
        assert gov.resolve(manifest.load_by_id(uc_id)).label not in parents, uc_id


# ------------------------------------------------- lakehouse holds restricted data
LH_LABEL = "Confidential \\ Anyone (unrestricted)"
LH_ID = "00000000-0000-0000-0000-0000000000c3"
TWO_LABELS = gov.LocalConfig(
    label_ids={"General \\ Anyone (unrestricted)": ZERO, LH_LABEL: LH_ID},
    tag_ids={"synthetic-data": "tag-1", "demo": "tag-2", "fixture": "tag-3"},
)


def _lh(uc: UseCase) -> gov.Target:
    return next(t for t in gov.targets(uc) if t.type == "Lakehouse")


def _spy_bulk(monkeypatch: pytest.MonkeyPatch, fake: FakeFabric) -> list[Any]:
    posted: list[Any] = []
    real = fake.call

    def spy(method: str, path: str, body: Any = None, **k: Any) -> Any:
        if path == "admin/items/bulkSetLabels":
            posted.append(body)
        return real(method, path, body, **k)

    monkeypatch.setattr(f, "call", spy)
    return posted


def test_lakehouse_label_and_tags_differ_when_restricted_data_exists() -> None:
    uc = make_uc({**RESTRICTED, "lakehouse_label": LH_LABEL})
    cfg = gov.resolve(uc)
    model = gov.targets(uc)[0]
    assert cfg.item_label(model) == cfg.label
    assert cfg.item_label(_lh(uc)) == LH_LABEL
    assert cfg.item_tags(model) == cfg.tags and "fixture" in cfg.tags
    assert cfg.item_tags(_lh(uc)) == ["synthetic-data", "demo"]


def test_no_lakehouse_label_means_lakehouse_is_not_labelled(
    fake: FakeFabric, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    uc = make_uc(RESTRICTED)
    assert gov.resolve(uc).item_label(_lh(uc)) is None
    gov.plan(uc, local=FULL_LOCAL)
    assert "lh_gold is NOT labelled" in capsys.readouterr().out
    assert run_apply(uc, tmp_path) == 0
    out = capsys.readouterr().out
    assert "[skipped] lakehouse label: lh_gold not labelled" in out
    lh = next(i for i in fake.items if i["type"] == "Lakehouse")
    assert "sensitivityLabel" not in lh
    assert all(i["sensitivityLabel"]["id"] == ZERO for i in fake.items if i is not lh)


def test_behaviour_unchanged_without_restricted_data() -> None:
    uc = make_uc({"tags": ["fixture"], "lakehouse_label": LH_LABEL})
    cfg = gov.resolve(uc)
    for t in gov.targets(uc):
        assert cfg.item_label(t) == cfg.label
        assert cfg.item_tags(t) == cfg.tags


def test_two_labels_two_requests_and_one_missing_id_is_exit_3(
    fake: FakeFabric,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    uc = make_uc({**RESTRICTED, "lakehouse_label": LH_LABEL})
    posted = _spy_bulk(monkeypatch, fake)
    assert run_apply(uc, tmp_path, TWO_LABELS) == 0
    assert [p["labelId"] for p in posted] == [ZERO, LH_ID]
    assert [len(p["items"]) for p in posted] == [3, 1]
    posted.clear()
    for i in fake.items:
        i.pop("sensitivityLabel", None)
    only_general = gov.LocalConfig(
        label_ids={"General \\ Anyone (unrestricted)": ZERO}, tag_ids=TWO_LABELS.tag_ids
    )
    capsys.readouterr()
    assert run_apply(uc, tmp_path, only_general) == gov.EXIT_NOT_APPLIED
    out = capsys.readouterr().out
    assert [p["labelId"] for p in posted] == [ZERO]
    assert "[not-applied] sensitivity label" in out
    assert f"'{LH_LABEL}' on lh_gold: not-applied" in out
    assert "on demo-gov_model, demo-gov_report, demo-gov_data_agent: ok" in out
    assert LH_ID not in out and ZERO not in out
    by_name = {i["displayName"]: i for i in fake.items}
    assert by_name["demo-gov_model"]["sensitivityLabel"]["id"] == ZERO
    assert "sensitivityLabel" not in by_name["lh_gold"]


def test_a_failed_group_is_a_failure(
    fake: FakeFabric, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    uc = make_uc({**RESTRICTED, "lakehouse_label": LH_LABEL})
    fake.label_status = 500
    assert run_apply(uc, tmp_path, TWO_LABELS) == gov.EXIT_FAILED
    assert "[failed] sensitivity label" in capsys.readouterr().out


def test_existing_different_label_is_left_alone_in_both_groups(
    fake: FakeFabric, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    uc = make_uc({**RESTRICTED, "lakehouse_label": LH_LABEL})
    fake.items[0]["sensitivityLabel"] = {"id": OTHER}
    fake.items[3]["sensitivityLabel"] = {"id": OTHER}
    assert run_apply(uc, tmp_path, TWO_LABELS) == 0
    out = capsys.readouterr().out
    assert fake.items[0]["sensitivityLabel"]["id"] == OTHER
    assert fake.items[3]["sensitivityLabel"]["id"] == OTHER
    assert "left unchanged: ['demo-gov_model']" in out
    assert "left unchanged: ['lh_gold']" in out


def test_public_lakehouse_label_equal_to_label_is_rejected() -> None:
    block: dict[str, Any] = {
        "public_shareable": True,
        "label": "Public",
        "lakehouse_label": "Public",
        "restricted_tables": ["person_detail"],  # lakehouse-only table
    }
    with pytest.raises(ManifestError, match="lakehouse_label equals label"):
        make_uc(block)
    # Same value spelled differently still counts as the same label.
    with pytest.raises(ManifestError, match="lakehouse_label equals label"):
        make_uc({**block, "label": "A/B", "lakehouse_label": "A \\ B"})
    # The label can come from the central defaults: resolve() catches that.
    default_label = "General \\ Anyone (unrestricted)"
    uc = make_uc({**block, "label": None, "lakehouse_label": default_label})
    with pytest.raises(ManifestError, match="lakehouse_label equals label"):
        gov.resolve(uc)
    # No restricted data: not an error.
    ok = make_uc(
        {"public_shareable": True, "label": "Public", "lakehouse_label": "Public"}
    )
    assert gov.resolve(ok).lakehouse_label == "Public"


def test_lakehouse_label_may_not_be_set_centrally(tmp_path: Path) -> None:
    path = tmp_path / "defaults.yaml"
    path.write_text(
        "defaults:\n  tags: [demo]\n  label: Public\n  endorsement: none\n"
        "  lakehouse_label: Public\n",
        encoding="utf-8",
    )
    with pytest.raises(ManifestError, match="lakehouse_label"):
        gov.resolve(make_uc(), path)


def test_plan_shows_the_lakehouse_on_its_own_line_without_ids(
    capsys: pytest.CaptureFixture[str],
) -> None:
    uc = make_uc({**RESTRICTED, "lakehouse_label": LH_LABEL})
    gov.plan(uc, local=TWO_LABELS)
    out = capsys.readouterr().out
    assert f"lh_gold: label {LH_LABEL}; tags (2): synthetic-data, demo" in out
    assert out.count("bulkSetLabels") == 2
    assert ZERO not in out and LH_ID not in out
    assert f"(lakehouse '{LH_LABEL}')" in gov.summary_line(uc)


def test_endorsement_stays_a_portal_step_with_the_reason_and_article(
    fake: FakeFabric, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    uc = make_uc({**RESTRICTED, "endorsement": "promoted"})
    gov.plan(uc, local=TWO_LABELS)
    plan_out = capsys.readouterr().out
    assert "endorse as 'promoted' in the portal" in plan_out
    assert "no supported API" in plan_out and gov.ENDORSEMENT_ARTICLE in plan_out
    assert run_apply(uc, tmp_path, TWO_LABELS) == 0  # a portal step never fails the run
    apply_out = capsys.readouterr().out
    assert "portal step: endorse as 'promoted'" in apply_out
    assert gov.ENDORSEMENT_ARTICLE in apply_out
    assert gov.ENDORSEMENT_ARTICLE.startswith("https://learn.microsoft.com/")


def test_restore_removes_tags_an_earlier_apply_put_on_the_lakehouse(
    fake: FakeFabric, tmp_path: Path
) -> None:
    uc = make_uc({**RESTRICTED, "lakehouse_label": LH_LABEL})
    assert run_apply(uc, tmp_path, TWO_LABELS) == 0
    lh = next(i for i in fake.items if i["type"] == "Lakehouse")
    lh["tags"].append({"id": "tag-3", "displayName": "fixture"})  # pre-change apply
    snap = next(tmp_path.glob("*.json"))
    assert gov.restore(uc, snap, gov.resolve(uc)) == 0
    assert all(i["tags"] == [] for i in fake.items)


def test_real_public_health_lakehouse_gets_neither_public_nor_aggregate_only() -> None:
    uc = manifest.load_by_id("public-health-safe-sharing")
    cfg = gov.resolve(uc)
    assert cfg.label == "Public"
    lake = _lh(uc)
    assert cfg.item_label(lake) == LH_LABEL
    assert "aggregate-only" in cfg.tags
    assert "aggregate-only" not in cfg.item_tags(lake)
    assert "small-cells-suppressed" not in cfg.item_tags(lake)
    assert set(cfg.item_tags(lake)) == {"synthetic-data", "demo"}
    for t in gov.targets(uc):
        if t.type != "Lakehouse":
            assert cfg.item_label(t) == "Public"
            assert "aggregate-only" in cfg.item_tags(t)
