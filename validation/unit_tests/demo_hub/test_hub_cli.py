"""hub up/down/status: mocked, no network, no npm. IDs are all-zero placeholders."""

from __future__ import annotations

import base64
import contextlib
import json
import re
import subprocess
from argparse import Namespace
from pathlib import Path
from typing import Any

import pytest

from scripts.demo_deploy import capacity, hub
from scripts.demo_deploy.__main__ import main
from scripts.demo_deploy.state import DeployState

CAP = "00000000-0000-0000-0000-000000000001"
HUB_ID = "00000000-0000-0000-0000-000000000009"


def _jwt(claims: dict[str, Any]) -> str:
    body = base64.urlsafe_b64encode(json.dumps(claims).encode()).decode().rstrip("=")
    return f"h.{body}.s"


def _args(tmp_path: Path, **kw: Any) -> Namespace:
    base = {
        "capacity_id": CAP,
        "prefix": "T - ",
        "profile": "smoke",
        "with_": None,
        "yes": False,
        "non_interactive": False,
        "state": str(tmp_path / "state.json"),
        "dry_run": False,
        "no_publish": True,
        "hub_workspace": None,
    }
    base.update(kw)
    return Namespace(**base)


def _lock(_name: str) -> contextlib.AbstractContextManager[None]:
    return contextlib.nullcontext()


class FakeFabric:
    """Records calls; ``ensure_workspace`` is stable per name."""

    def __init__(self, claims: dict[str, Any] | None = None) -> None:
        self.claims = claims or {"upn": "u@example.test", "tid": "t"}
        self.calls: list[tuple[str, str]] = []
        self.ids: dict[str, str] = {}
        self.delete_status = 200

    def token(self, *_a: Any) -> str:
        return _jwt(self.claims)

    def call(self, method: str, path: str, body: Any = None, **_k: Any):  # type: ignore[no-untyped-def]
        self.calls.append((method, path))
        if path == "capacities":
            return 200, {}, {"value": [{"id": CAP.upper()}]}
        if method == "DELETE":
            return self.delete_status, {}, {}
        return 200, {}, {}

    def ensure_workspace(self, name: str, _cap: str) -> str:
        n = len(self.ids) + 10
        return self.ids.setdefault(name, f"00000000-0000-0000-0000-{n:012d}")

    def find_workspace(self, _name: str) -> str | None:
        return None


@pytest.fixture
def fake(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> FakeFabric:
    fk = FakeFabric()
    for name in ("token", "call", "ensure_workspace", "find_workspace"):
        monkeypatch.setattr(hub.f, name, getattr(fk, name))
    monkeypatch.setenv("FABRIC_POC_HASH_SALT", "x")
    monkeypatch.setattr(hub, "write_catalog", lambda _s: 0)
    monkeypatch.setattr(hub, "RAYFIN_YML", tmp_path / "rayfin.yml")
    monkeypatch.setattr(hub, "RAYFIN_ENV", tmp_path / ".env")
    monkeypatch.setattr(
        hub, "RAYFIN_TEMPLATE", hub.REPO_ROOT / "demo-hub/rayfin/rayfin.template.yml"
    )
    # write_rayfin_config defaults were bound at def time: wrap
    orig = hub.write_rayfin_config
    monkeypatch.setattr(
        hub,
        "write_rayfin_config",
        lambda st: orig(
            st, hub.RAYFIN_TEMPLATE, tmp_path / "rayfin.yml", tmp_path / ".env"
        ),
    )
    # extras: no real deploys
    from scripts.demo_deploy.extras import cms, jumpstarts, openfda

    monkeypatch.setattr(
        cms, "deploy_cms", lambda *a, **k: fk.calls.append(("EXTRA", "cms")) or {}
    )
    monkeypatch.setattr(
        openfda,
        "deploy_openfda",
        lambda *a, **k: fk.calls.append(("EXTRA", "openfda")) or {},
    )
    monkeypatch.setattr(
        jumpstarts,
        "install_jumpstarts",
        lambda *_a, ids=None, **_k: {i: {"status": "installed"} for i in ids},
    )
    return fk


def _deploy_fn(state_log: list[str]):  # type: ignore[no-untyped-def]
    def deploy(uc, _dry, state):  # type: ignore[no-untyped-def]
        state_log.append(uc.id)
        ws = f"00000000-0000-0000-0000-{len(state_log) + 100:012d}"
        kind = "va" if uc.id.startswith("va-") else "usecase"
        state.record_workspace(uc.workspace_name, ws, kind, f"usecase:{uc.id}")
        state.record_item(
            uc.workspace_name, "SemanticModel", f"{uc.id}_model", ws[:-3] + "777"
        )
        return 0

    return deploy


def _up(args: Namespace, deployed: list[str] | None = None, **kw: Any) -> int:
    return hub.run_up(
        args,
        deploy_fn=_deploy_fn(deployed if deployed is not None else []),
        lock_fn=_lock,
        collisions_fn=lambda _p: False,
        **kw,
    )


def test_dry_run_prints_plan_without_api_calls(
    fake: FakeFabric, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _up(_args(tmp_path, dry_run=True)) == 0
    out = capsys.readouterr().out
    assert "DRY RUN" in out
    assert "use case: va-disability-claims-backlog" in out
    assert "T - CMS Medicare Part D Demo" in out
    assert "T - Hub" in out
    assert "openfda" not in out.lower()
    assert fake.calls == []


def test_profiles_contents() -> None:
    smoke = hub.load_profile("smoke")
    assert hub.VA_USECASE in smoke["usecases"] and len(smoke["usecases"]) == 4
    assert smoke["extras"] == ["cms"] and len(smoke["jumpstarts"]) == 1
    default = hub.load_profile("default")
    from scripts.demo_deploy.extras.jumpstarts import JUMPSTART_ALLOW_LIST
    from scripts.demo_deploy.manifest import list_ids

    # The only use case kept out of the hub is the deliberate anti-pattern (hub: false).
    hidden = "public-health-overwide-antipattern"
    assert hidden in list_ids()
    assert default["usecases"] == [i for i in list_ids() if i != hidden]
    assert default["jumpstarts"] == list(JUMPSTART_ALLOW_LIST)
    assert "openfda" not in default["extras"] + smoke["extras"]


def test_down_refuses_empty_prefix(fake: FakeFabric, tmp_path: Path) -> None:
    for p in ("", "   "):
        assert (
            hub.run_down(Namespace(prefix=p, yes=True, state=str(tmp_path / "s.json")))
            == 2
        )
    assert not [c for c in fake.calls if c[0] == "DELETE"]


def test_down_only_deletes_recorded_prefix_matches(
    fake: FakeFabric, tmp_path: Path
) -> None:
    path = tmp_path / "s.json"
    st = DeployState(path)
    st.record_workspace("T - A", "00000000-0000-0000-0000-00000000000a", "usecase", "x")
    st.record_workspace("T - Hub", HUB_ID, "hub", "hub")
    st.record_workspace(
        "Other - B", "00000000-0000-0000-0000-00000000000b", "usecase", "x"
    )
    st.save()
    assert hub.run_down(Namespace(prefix="T - ", yes=True, state=str(path))) == 0
    deleted = sorted(p for m, p in fake.calls if m == "DELETE")
    assert deleted == sorted(
        ["workspaces/00000000-0000-0000-0000-00000000000a", f"workspaces/{HUB_ID}"]
    )
    assert list(DeployState.load(path).workspaces) == ["Other - B"]
    # idempotent on 404
    fake.delete_status = 404
    assert hub.run_down(Namespace(prefix="T - ", yes=True, state=str(path))) == 0


def test_down_needs_confirmation(fake: FakeFabric, tmp_path: Path) -> None:
    st = DeployState(tmp_path / "s.json")
    st.record_workspace("T - A", "00000000-0000-0000-0000-00000000000a", "usecase", "x")
    st.save()
    args = Namespace(prefix="T - ", yes=False, state=str(tmp_path / "s.json"))
    assert hub.run_down(args, input_fn=lambda _p: "no") == 2
    assert not [c for c in fake.calls if c[0] == "DELETE"]


def test_render_omits_undeployed_connectors() -> None:
    template = (hub.REPO_ROOT / "demo-hub/rayfin/rayfin.template.yml").read_text(
        encoding="utf-8"
    )
    only_va = {
        "va": {
            "VA_WORKSPACE_ID": "00000000-0000-0000-0000-000000000002",
            "VA_MODEL_ID": "00000000-0000-0000-0000-000000000003",
        }
    }
    out = hub.render_rayfin(template, only_va)
    assert "${" not in out
    assert "name: va" in out and "name: cms" not in out
    assert "00000000-0000-0000-0000-000000000002" in out
    none = hub.render_rayfin(template, {})
    assert "${" not in none and "connectors: []" in none and "name: va" not in none


def test_up_renders_only_deployed_models(fake: FakeFabric, tmp_path: Path) -> None:
    # CMS extra is mocked (records no model), VA manifest records one: only `va` survives
    assert _up(_args(tmp_path)) == 0
    yml = (tmp_path / "rayfin.yml").read_text(encoding="utf-8")
    env = (tmp_path / ".env").read_text(encoding="utf-8")
    assert "name: va" in yml and "name: cms" not in yml and "${" not in yml
    assert "VA_MODEL_ID=" in env and "CMS_MODEL_ID" not in env
    st = DeployState.load(tmp_path / "state.json")
    assert any(r["kind"] == "hub" for r in st.workspaces.values())


def test_openfda_absent_by_default_and_refused_noninteractive(
    fake: FakeFabric, tmp_path: Path
) -> None:
    assert _up(_args(tmp_path)) == 0
    assert ("EXTRA", "openfda") not in fake.calls
    refused = _args(tmp_path, with_="openfda", non_interactive=True)
    assert _up(refused) == 2
    assert ("EXTRA", "openfda") not in fake.calls
    assert _up(_args(tmp_path, with_="openfda", non_interactive=True, yes=True)) == 0
    assert ("EXTRA", "openfda") in fake.calls


def test_openfda_typed_confirmation(fake: FakeFabric, tmp_path: Path) -> None:
    assert _up(_args(tmp_path, with_="openfda"), input_fn=lambda _p: "nope") == 2
    assert _up(_args(tmp_path, with_="openfda"), input_fn=lambda _p: "openfda") == 0


def test_capacity_never_scaled(
    fake: FakeFabric, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def boom(*_a: Any, **_k: Any) -> None:
        raise AssertionError("capacity touched")

    for name in ("get", "resume", "scale", "close_out", "resource_id"):
        monkeypatch.setattr(capacity, name, boom)
    assert _up(_args(tmp_path)) == 0


def test_second_up_is_idempotent(fake: FakeFabric, tmp_path: Path) -> None:
    assert _up(_args(tmp_path)) == 0
    first = DeployState.load(tmp_path / "state.json").data["workspaces"]
    assert _up(_args(tmp_path)) == 0
    second = DeployState.load(tmp_path / "state.json").data["workspaces"]
    assert first == second
    assert len([w for w in second.values() if w["kind"] == "hub"]) == 1


def _proc(rc: int, out: str = "", err: str = "") -> subprocess.CompletedProcess[str]:
    return subprocess.CompletedProcess([], rc, out, err)


def _publish_with(
    monkeypatch: pytest.MonkeyPatch, rayfin: subprocess.CompletedProcess[str]
) -> list[list[str]]:
    seen: list[list[str]] = []

    def run(
        cmd: list[str], cwd: Any = None, env: Any = None
    ) -> subprocess.CompletedProcess[str]:
        seen.append(cmd)
        if cmd[:2] == ["npx", "rayfin"]:
            seen.append(
                [f"ENV:{sorted(k for k in (env or {}) if k.startswith('RAYFIN'))}"]
            )
            return rayfin
        return _proc(0)

    monkeypatch.setattr(hub, "_run", run)
    return seen


def test_hosting_url_from_rayfin_json(
    fake: FakeFabric,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    url = "https://hub.example.test/app"
    seen = _publish_with(
        monkeypatch,
        _proc(0, "noise\n" + json.dumps({"deployment": {"hostingUrl": url}})),
    )
    st = DeployState(tmp_path / "s.json")
    rc = hub.publish(st, HUB_ID, non_interactive=True, sp=False, prefix="T - ")
    assert rc == 0
    assert st.data["app"]["hosting_url"] == url
    assert f"hub published: {url}" in capsys.readouterr().out
    assert ["npm", "ci"] in seen and ["npm", "run", "build:fabric"] in seen
    assert any(
        "RAYFIN_ENCRYPTION_FALLBACK_ENABLED" in s[0] and "RAYFIN_TOKEN" in s[0]
        for s in seen
        if s and s[0].startswith("ENV:")
    )
    assert any("--allow-takeover" in c for c in seen) is False


def test_known_limitation_exit_code(
    fake: FakeFabric,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    err = json.dumps(
        {
            "status": "error",
            "error": "401 Unauthorized: service principal not supported",
            "code": "up-failed",
        }
    )
    _publish_with(monkeypatch, _proc(1, err))
    st = DeployState(tmp_path / "s.json")
    rc = hub.publish(st, HUB_ID, non_interactive=True, sp=True, prefix="T - ")
    out = capsys.readouterr().out
    assert rc == hub.EXIT_KNOWN_LIMITATION == 3
    assert "known-limitation" in out and "hub status" in out
    assert HUB_ID not in out
    # same failure as a user is a plain failure, not a known limitation
    assert hub.publish(st, HUB_ID, non_interactive=False, sp=False, prefix="T - ") == 1


def test_failed_deploy_step_outranks_known_limitation(
    fake: FakeFabric, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # A known-limitation publish (green CI job) must not hide a demo that never deployed.
    monkeypatch.setattr(hub, "publish", lambda *_a, **_k: hub.EXIT_KNOWN_LIMITATION)

    def failing_deploy(uc, _dry, state):  # type: ignore[no-untyped-def]
        return 1 if uc.id == hub.VA_USECASE else 0

    rc = hub.run_up(
        _args(tmp_path, no_publish=False),
        deploy_fn=failing_deploy,
        lock_fn=_lock,
        collisions_fn=lambda _p: False,
    )
    assert rc == hub.EXIT_FAILED
    # with every step deployed, the known-limitation code still comes through
    assert _up(_args(tmp_path, no_publish=False)) == hub.EXIT_KNOWN_LIMITATION


def test_sp_detection() -> None:
    assert hub.is_service_principal(_jwt({"idtyp": "app", "upn": "x"}))
    assert hub.is_service_principal(_jwt({"tid": "t"}))
    assert not hub.is_service_principal(_jwt({"upn": "u@example.test"}))


def test_sp_workspace_create_denied_names_setting(
    fake: FakeFabric,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    fake.claims = {"idtyp": "app"}
    orig = fake.call
    monkeypatch.setattr(
        hub.f,
        "call",
        lambda m, p, b=None, **k: (
            (403, {}, {}) if (m, p) == ("POST", "workspaces") else orig(m, p, b, **k)
        ),
    )
    assert _up(_args(tmp_path)) == 1
    assert "Service principals can create workspaces" in capsys.readouterr().err


def test_cli_dry_run_and_status_hub_id(
    fake: FakeFabric, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    rc = main(
        [
            "hub",
            "up",
            "--capacity-id",
            CAP,
            "--prefix",
            "T - ",
            "--profile",
            "smoke",
            "--dry-run",
        ]
    )
    assert rc == 0 and "hub workspace: 'T - Hub'" in capsys.readouterr().out
    st = DeployState(tmp_path / "s.json")
    st.record_workspace("T - Hub", HUB_ID, "hub", "hub")
    st.save()
    assert (
        main(
            [
                "hub",
                "status",
                "--prefix",
                "T - ",
                "--state",
                str(tmp_path / "s.json"),
                "--hub-id",
            ]
        )
        == 0
    )
    assert capsys.readouterr().out.strip() == HUB_ID


def test_up_finishes_cms_data_after_publish(
    fake: FakeFabric, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from scripts.demo_deploy.extras import cms

    order: list[str] = []
    monkeypatch.setattr(
        cms, "deploy_cms", lambda *_a, **_k: {"jobs": {"cms_pipeline": "job-1"}}
    )
    monkeypatch.setattr(hub, "publish", lambda *_a, **_k: order.append("publish") or 0)
    monkeypatch.setattr(
        cms, "finish_cms_data", lambda _ws, job: order.append(f"finish {job}")
    )
    assert _up(_args(tmp_path, no_publish=False)) == 0
    assert order == ["publish", "finish job-1"]


def test_up_fails_when_cms_data_does_not_load(
    fake: FakeFabric,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    from scripts.demo_deploy.extras import cms

    def boom(*_a: Any) -> None:
        raise RuntimeError("cms_pipeline ended Failed")

    monkeypatch.setattr(
        cms, "deploy_cms", lambda *_a, **_k: {"jobs": {"cms_pipeline": "job-1"}}
    )
    monkeypatch.setattr(cms, "finish_cms_data", boom)
    assert _up(_args(tmp_path)) == hub.EXIT_FAILED
    err = capsys.readouterr().err
    assert "cms_pipeline ended Failed" in err and "cms data" in err


def test_status_reports_newest_cms_pipeline_run(
    fake: FakeFabric,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    st = DeployState(tmp_path / "s.json")
    st.record_workspace("T - CMS", HUB_ID, "showcase", "extras.cms.lakehouse")
    st.record_item("T - CMS", "DataPipeline", "cms_pipeline", HUB_ID)
    st.save()
    args = Namespace(prefix="T - ", state=str(st.path), hub_id=False)
    assert hub.run_status(args) == 0
    assert "cms_pipeline: no runs" in capsys.readouterr().out
    runs = [
        {"status": "Completed", "startTimeUtc": "2026-12-01T00:00:00"},
        {"status": "InProgress", "startTimeUtc": "2026-12-02T00:00:00"},
    ]
    monkeypatch.setattr(hub.f, "call", lambda *_a, **_k: (200, {}, {"value": runs}))
    assert hub.run_status(args) == 0
    assert "cms_pipeline: InProgress" in capsys.readouterr().out


def test_no_real_guids_in_module() -> None:
    src = Path(hub.__file__).read_text(encoding="utf-8")
    assert not re.search(
        r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", src
    )
