"""Tests for scripts/demo_deploy/dlp.py: plan-by-default DLP tool (no PowerShell run)."""

from __future__ import annotations

import json
import re
import socket
import subprocess
import urllib.request
from pathlib import Path
from typing import Any

import pytest

from scripts.demo_deploy import dlp
from scripts.demo_deploy import governance as gov

WS = "11111111-2222-3333-4444-555555555555"
OTHER_WS = "99999999-8888-7777-6666-555555555555"


@pytest.fixture(autouse=True)
def _isolated(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(dlp, "SCRIPT_DIR", tmp_path / "scripts")
    monkeypatch.setattr(dlp, "SNAPSHOT_DIR", tmp_path / "snap")
    monkeypatch.setattr(dlp, "STATE_DIR", tmp_path / "state")
    monkeypatch.setattr(gov, "LOCAL_PATH", tmp_path / "governance.local.yaml")
    monkeypatch.delenv(dlp.ENV_WORKSPACE_ID, raising=False)


def _definition(**kw: Any) -> dlp.DlpDefinition:
    return dlp.DlpDefinition(workspace_id=WS, **kw)


def _matching_state(d: dlp.DlpDefinition) -> dict[str, Any]:
    return {
        "policy": {
            "name": d.policy_name,
            "comment": d.comment,
            "mode": d.mode,
            "locations": [WS],
            "allScope": False,
        },
        "rules": [
            {
                "name": "whatever the live rule is called",
                "sits": d.sit_names,
                "tip": d.new_rule_tip,
                "alert": [a.lower() for a in d.new_rule_alert],
                "block": False,
            }
        ],
    }


# ------------------------------------------------------------------------- plan
def test_plan_makes_no_calls(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def boom(*_a: object, **_k: object) -> None:
        raise AssertionError("network or process used by plan")

    monkeypatch.setattr(socket.socket, "connect", boom)
    monkeypatch.setattr(socket, "create_connection", boom)
    monkeypatch.setattr(subprocess, "run", boom)
    monkeypatch.setattr(subprocess, "Popen", boom)
    monkeypatch.setattr(urllib.request, "urlopen", boom)
    assert dlp.main(["plan", "--workspace-id", WS]) == 0
    out = capsys.readouterr().out
    assert dlp.DEMO_POLICY_NAME in out
    assert f"-PowerBIDlpLocation {WS}" in out
    assert "-PowerBIDlpLocation @($WorkspaceId)" in out
    assert "Connect-IPPSSession -DisableWAM" in out
    assert (dlp.SCRIPT_DIR / "apply.ps1").is_file()


def test_plan_without_workspace_id_says_so(capsys: pytest.CaptureFixture[str]) -> None:
    assert dlp.main(["plan"]) == dlp.EXIT_USAGE
    out = capsys.readouterr().out
    assert "No isolated workspace id is available" in out
    assert not (dlp.SCRIPT_DIR / "apply.ps1").exists()


def test_workspace_id_from_local_yaml_and_state(tmp_path: Path) -> None:
    gov.LOCAL_PATH.write_text(
        f"dlp:\n  workspace_id: {WS}\n  tip_text: hi\n", encoding="utf-8"
    )
    s = dlp.load_settings()
    assert s.workspace_id == WS and s.tip_text == "hi"
    gov.LOCAL_PATH.unlink()
    (tmp_path / "state").mkdir()
    state = {
        "workspaces": {
            "w": {"id": OTHER_WS, "source": f"usecase:{dlp.ISOLATED_USE_CASE}"}
        }
    }
    (tmp_path / "state" / "default.json").write_text(
        json.dumps(state), encoding="utf-8"
    )
    assert dlp.load_settings().workspace_id == OTHER_WS


# ------------------------------------------------------------------------ scope
@pytest.mark.parametrize("bad", [None, "", "  ", "All", "all", "not-a-guid", "*"])
def test_scope_refuses_tenant_wide_or_empty(bad: str | None) -> None:
    with pytest.raises(dlp.DlpError):
        dlp.validate_scope(bad)


def test_script_scope_is_only_the_workspace() -> None:
    script = dlp.build_apply_script(_definition(), Path("r.json"), Path("s.json"))
    assert script.count(WS) == 1 or f"'{WS}'" in script
    assert "-PowerBIDlpLocation @($WorkspaceId)" in script
    assert "$WorkspaceId = '" + WS + "'" in script
    for wide in ("ExchangeLocation", "SharePointLocation", "TeamsLocation", "'All'"):
        assert wide not in script
    with pytest.raises(dlp.DlpError):
        dlp.build_apply_script(
            dlp.DlpDefinition(workspace_id="All"), Path("r"), Path("s")
        )


# ------------------------------------------------------------------------ apply
def test_apply_refuses_without_flag(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def boom(*_a: object, **_k: object) -> None:
        raise AssertionError("must not run")

    monkeypatch.setattr(subprocess, "run", boom)
    assert dlp.main(["apply", "--workspace-id", WS]) == dlp.EXIT_USAGE
    assert "--apply" in capsys.readouterr().out
    assert not dlp.SCRIPT_DIR.exists()


def _runner_with(result: dict[str, Any], seen: list[list[str]]) -> dlp.Runner:
    def run(argv: list[str]) -> int:
        seen.append(argv)
        (dlp.SCRIPT_DIR / "apply-result.json").write_text(
            json.dumps(result), encoding="utf-8"
        )
        return 0

    return run


def test_apply_no_change_is_a_noop(capsys: pytest.CaptureFixture[str]) -> None:
    d = _definition()
    seen: list[list[str]] = []
    result = {
        "status": "no-change",
        "snapshot": "x.json",
        "before": _matching_state(d),
        "changes": [],
    }
    ns = dlp.build_parser().parse_args(["apply", "--apply", "--workspace-id", WS])
    assert dlp.cmd_apply(ns, _runner_with(result, seen)) == 0
    out = capsys.readouterr().out
    assert "no change" in out
    # One session, list argv, a .ps1 file, never an inline command.
    assert len(seen) == 1 and "-File" in seen[0] and "-Command" not in seen[0]
    assert seen[0][-1].endswith("apply.ps1")


def test_apply_reports_differences_and_verifies_read_back(
    capsys: pytest.CaptureFixture[str],
) -> None:
    d = _definition(tip_text="the configured tip")
    gov.LOCAL_PATH.write_text(
        "dlp:\n  tip_text: the configured tip\n", encoding="utf-8"
    )
    before = _matching_state(d)
    before["rules"][0]["tip"] = "old tip"
    before["policy"]["comment"] = "made by hand"
    result = {
        "status": "changed",
        "snapshot": "x.json",
        "before": before,
        "changes": ["updated rule", "added repo marker to policy comment"],
        "after": _matching_state(d),
    }
    ns = dlp.build_parser().parse_args(["apply", "--apply", "--workspace-id", WS])
    assert dlp.cmd_apply(ns, _runner_with(result, [])) == 0
    out = capsys.readouterr().out
    assert "policy tip text differs" in out and "repo marker" in out
    assert "Read-back matches" in out


def test_apply_fails_when_read_back_differs() -> None:
    d = _definition()
    after = _matching_state(d)
    after["rules"][0]["block"] = True
    result = {
        "status": "changed",
        "before": None,
        "changes": ["created rule"],
        "after": after,
    }
    assert dlp.report_apply(result, d) == dlp.EXIT_FAILED


def test_foreign_policy_is_refused() -> None:
    assert dlp.is_managed(dlp.DEMO_POLICY_NAME, "")  # the hand-made live policy
    assert dlp.is_managed("Any name", f"x {dlp.MARKER}")
    assert not dlp.is_managed("Finance DLP", "created by someone else")
    assert not dlp.is_managed("Demo - over-wide model detection", "")  # near miss
    script = dlp.build_apply_script(_definition(), Path("r.json"), Path("s.json"))
    assert "-ceq $DemoName" in script and ".Contains($Marker)" in script
    refusal = script.index("$refusal = ''")
    assert (
        refusal
        < script.index("New-DlpCompliancePolicy")
        < script.index("Set-DlpCompliancePolicy")
    )
    res = {"status": "refused", "reason": "the policy was not created by this repo"}
    assert dlp.report_apply(res, _definition()) == dlp.EXIT_FAILED


def test_all_scope_and_extra_rules_are_refused_in_diff() -> None:
    d = _definition()
    state = _matching_state(d)
    state["policy"]["allScope"] = True
    assert any("tenant-wide" in x for x in dlp.diff_state(state, d))
    state = _matching_state(d)
    state["rules"].append(dict(state["rules"][0]))
    assert any("2 rules" in x for x in dlp.diff_state(state, d))


def test_diff_equal_is_empty_and_scope_drift_is_found() -> None:
    d = _definition()
    assert dlp.diff_state(_matching_state(d), d) == []
    state = _matching_state(d)
    state["policy"]["locations"] = [WS, OTHER_WS]
    assert any("policy scope" in x for x in dlp.diff_state(state, d))
    assert any(
        "does not exist" in x for x in dlp.diff_state({"policy": None, "rules": []}, d)
    )


def test_snapshot_comes_before_any_change_in_the_script() -> None:
    script = dlp.build_apply_script(_definition(), Path("r.json"), Path("s.json"))
    snap = script.index("[System.IO.File]::Move($tmp, $SnapshotPath)")
    reads = script.index("Get-DlpCompliancePolicy")
    for cmdlet in (
        "New-DlpCompliancePolicy",
        "Set-DlpCompliancePolicy",
        "New-DlpComplianceRule",
        "Set-DlpComplianceRule",
    ):
        assert reads < snap < script.index(cmdlet)
    assert "Disconnect-ExchangeOnline" in script.split("finally")[1]
    assert "Connect-IPPSSession -DisableWAM" in script


def test_snapshot_path_is_never_overwritten(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(dlp, "_stamp", lambda: "20260101T000000000000Z")
    first = dlp.snapshot_path(tmp_path / "s")
    first.write_text("{}", encoding="utf-8")
    with pytest.raises(dlp.DlpError):
        dlp.snapshot_path(tmp_path / "s")


def test_missing_pwsh_exits_nonzero(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(dlp.shutil, "which", lambda _n: None)
    assert dlp.main(["apply", "--apply", "--workspace-id", WS]) == dlp.EXIT_MISSING_TOOL
    assert "Install" in capsys.readouterr().out


def test_missing_module_exits_nonzero(capsys: pytest.CaptureFixture[str]) -> None:
    result = {"status": "module-missing"}
    assert dlp.report_apply(result, _definition()) == dlp.EXIT_MISSING_TOOL
    assert "Install-Module ExchangeOnlineManagement" in capsys.readouterr().out


# ----------------------------------------------------------------------- status
def test_status_script_has_no_mutating_cmdlet() -> None:
    script = dlp.build_status_script(_definition(), Path("r.json"))
    body = (
        script.replace("Save-Result", "")
        .replace("ConvertTo-Json", "")
        .replace("Set-Content", "")
    )
    body = body.replace("New-Item", "").replace("Disconnect-ExchangeOnline", "")
    body = body.replace("New-Object", "")  # the in-memory change list in the header
    assert not re.findall(
        r"\b(New|Set|Remove|Add|Enable|Disable|Update|Clear|Start|Stop)-[A-Za-z]+",
        body.replace("Import-Module", ""),
    )
    for needed in (
        "Get-DlpCompliancePolicy",
        "Get-DlpComplianceRule",
        "Search-UnifiedAuditLog",
    ):
        assert needed in script
    assert "Connect-IPPSSession -DisableWAM" in script and "finally" in script


def test_status_runs_one_session_and_reports(
    capsys: pytest.CaptureFixture[str],
) -> None:
    res = {
        "status": "ok",
        "checked_utc": "now",
        "policies": [
            {
                "name": dlp.DEMO_POLICY_NAME,
                "managed": True,
                "mode": "Enable",
                "locations": [WS],
            }
        ],
        "policy_rules": [{"name": "r", "sits": ["a"], "alert": ["x"], "block": False}],
        "alert_read": {"supported": False},
        "audit": {"days": 14, "count": 0},
    }
    seen: list[list[str]] = []

    def run(argv: list[str]) -> int:
        seen.append(argv)
        (dlp.SCRIPT_DIR / "status-result.json").write_text(
            json.dumps(res), encoding="utf-8"
        )
        return 0

    ns = dlp.build_parser().parse_args(["status", "--workspace-id", WS])
    assert dlp.cmd_status(ns, run) == 0
    assert len(seen) == 1
    assert "1 created by this repo" in capsys.readouterr().out


# ---------------------------------------------------------------------- quoting
def test_ps_quote_escapes_quotes() -> None:
    assert dlp.ps_quote("it's") == "'it''s'"
    assert dlp.ps_quote("\u2018x\u2019") == "'\u2018\u2018x\u2019\u2019'"
    with pytest.raises(dlp.DlpError):
        dlp.ps_quote("a\x00b")


def test_quote_in_tip_text_cannot_break_out() -> None:
    tip = "Don't share'; Remove-DlpCompliancePolicy -Identity x; '"
    script = dlp.build_apply_script(
        _definition(tip_text=tip), Path("r.json"), Path("s.json")
    )
    quoted = dlp.ps_quote(tip)
    assert f"$Tip = {quoted}" in script
    assert "Don''t share''; Remove-DlpCompliancePolicy -Identity x; ''" in script
    assert "\nRemove-DlpCompliancePolicy" not in script


def test_generated_script_has_no_credentials_or_inline_commands() -> None:
    script = dlp.build_apply_script(_definition(), Path("r.json"), Path("s.json"))
    assert "-Credential" not in script and "Password" not in script
    assert "-TenantId" not in script and "-Organization" not in script


# ------------------------------------------------ review fixes: overwrite, partial
def test_script_changes_existing_objects_only_with_overwrite() -> None:
    plain = dlp.build_apply_script(_definition(), Path("r.json"), Path("s.json"))
    assert "$Overwrite = $false" in plain
    allowed = dlp.build_apply_script(
        _definition(), Path("r.json"), Path("s.json"), overwrite=True
    )
    assert "$Overwrite = $true" in allowed
    # The gate sits before every Set- cmdlet and stops with a distinct exit code.
    gate = plain.index("-not $Overwrite")
    assert gate < plain.index("Set-DlpCompliancePolicy")
    assert gate < plain.index("Set-DlpComplianceRule")
    assert "$exitCode = 4" in plain and "'needs-overwrite'" in plain


def test_only_differing_parameters_are_passed() -> None:
    script = dlp.build_apply_script(_definition(), Path("r.json"), Path("s.json"))
    assert "Set-DlpComplianceRule @ruleSet" in script
    # The old call passed every field at once.
    assert "Set-DlpComplianceRule -Identity" not in script
    for param in (
        "$ruleSet.NotifyPolicyTipCustomText",
        "$ruleSet.GenerateAlert",
        "$ruleSet.BlockAccess",
    ):
        assert param in script
    # NotifyUser is creation-only: never on the update path.
    update = script[script.index("Set-DlpComplianceRule @ruleSet") :]
    assert "-NotifyUser" not in update.split("Save-Result")[0]


def test_tip_and_alert_are_compared_only_when_configured() -> None:
    unset = dlp.build_apply_script(_definition(), Path("r"), Path("s"))
    assert "$CompareTip = $false" in unset and "$CompareAlert = $false" in unset
    configured = dlp.build_apply_script(
        _definition(tip_text="t", alert_recipients=("a@example.com",)),
        Path("r"),
        Path("s"),
    )
    assert "$CompareTip = $true" in configured
    assert "$CompareAlert = $true" in configured
    d = _definition()
    state = _matching_state(d)
    state["rules"][0]["tip"] = "hand-written tip"
    state["rules"][0]["alert"] = ["someone-else"]
    assert dlp.diff_state(state, d) == []


def test_differing_rule_without_overwrite_changes_nothing_and_exits_nonzero(
    capsys: pytest.CaptureFixture[str],
) -> None:
    result = {
        "status": "needs-overwrite",
        "reason": "the live policy or rule differs; nothing was changed",
        "snapshot": "x.json",
        "changes": [],
        "differences": [
            {"field": "rule block access", "live": "True", "wanted": "False"}
        ],
    }
    code = dlp.report_apply(result, _definition())
    out = capsys.readouterr().out
    assert code == dlp.EXIT_NEEDS_OVERWRITE != 0
    assert "live 'True' -> wanted 'False'" in out
    assert "--overwrite-rule" in out
    assert "info type by name" in out  # says which fields were compared


def test_apply_passes_overwrite_flag_to_the_script() -> None:
    seen: list[str] = []

    def run(argv: list[str]) -> int:
        seen.append(Path(argv[-1]).read_text(encoding="utf-8-sig"))
        (dlp.SCRIPT_DIR / "apply-result.json").write_text(
            json.dumps({"status": "no-change", "before": None}), encoding="utf-8"
        )
        return 0

    ns = dlp.build_parser().parse_args(["apply", "--apply", "--workspace-id", WS])
    dlp.cmd_apply(ns, run)
    ns = dlp.build_parser().parse_args(
        ["apply", "--apply", "--overwrite-rule", "--workspace-id", WS]
    )
    dlp.cmd_apply(ns, run)
    assert "$Overwrite = $false" in seen[0] and "$Overwrite = $true" in seen[1]


def test_partial_failure_reports_the_changes_already_made(
    capsys: pytest.CaptureFixture[str],
) -> None:
    result = {
        "status": "error",
        "reason": "rule step threw",
        "snapshot": "snap-1.json",
        "changes": ["updated policy (Mode)"],
        "partial": True,
    }
    assert dlp.report_apply(result, _definition()) == dlp.EXIT_FAILED
    out = capsys.readouterr().out
    assert "PARTIAL RUN" in out and "updated policy (Mode)" in out
    assert "snap-1.json" in out
    script = dlp.build_apply_script(_definition(), Path("r"), Path("s"))
    catch = script.split("} catch {")[1].split("} finally")[0]
    assert "$result.changes = @($changes)" in catch


def test_unknown_scope_stops_and_never_readds(
    capsys: pytest.CaptureFixture[str],
) -> None:
    script = dlp.build_apply_script(_definition(), Path("r"), Path("s"))
    assert "Test-UnknownScope" in script and "'scope-unknown'" in script
    assert script.index("$curState.scopeUnknown") < script.index(
        "New-DlpCompliancePolicy"
    )
    result = {
        "status": "scope-unknown",
        "reason": "scope did not come back as workspace ids",
        "snapshot": "s.json",
    }
    assert dlp.report_apply(result, _definition()) == dlp.EXIT_SCOPE_UNKNOWN
    out = capsys.readouterr().out
    assert "nothing was re-added" in out.lower()
    state = _matching_state(_definition())
    state["policy"]["scopeUnknown"] = True
    assert any("scope is unknown" in x for x in dlp.diff_state(state, _definition()))


def test_empty_scope_counts_as_unknown() -> None:
    script = dlp.build_apply_script(_definition(), Path("r"), Path("s"))
    body = script[script.index("function Test-UnknownScope") :].split("\n}\n")[0]
    assert "Count -eq 0) { return $true }" in body
    assert "return $false }" not in body


def test_missing_rule_on_an_existing_policy_is_gated() -> None:
    script = dlp.build_apply_script(_definition(), Path("r"), Path("s"))
    assert script.index("'rule (missing)'") < script.index("-not $Overwrite")


def test_extra_live_types_are_kept_and_not_a_difference() -> None:
    d = _definition()
    state = _matching_state(d)
    state["rules"][0]["sits"] = [*d.sit_names, "Demo synthetic person ID"]
    assert dlp.diff_state(state, d) == []
    state["rules"][0]["sits"] = d.sit_names[:1]
    assert any("lacks" in x for x in dlp.diff_state(state, d))


def test_unreadable_rule_is_refused_in_diff_not_called_lacking() -> None:
    d = _definition()
    for sits in ([], d.sit_names):
        state = _matching_state(d)
        state["rules"][0] |= {"sits": sits, "unreadable": True}
        assert dlp.diff_state(state, d) == [
            "rule condition could not be read: refused, check the rule in the portal"
        ]


def test_demo_policy_name_needs_no_comment_marker() -> None:
    d = _definition()
    state = _matching_state(d)
    state["policy"]["comment"] = "written by hand in the portal"
    assert dlp.diff_state(state, d) == []


def test_unreadable_or_advanced_rule_is_refused_before_any_change() -> None:
    script = dlp.build_apply_script(_definition(), Path("r"), Path("s"))
    assert "$ruleSet.ContentContainsSensitiveInformation" not in script
    for text in ("could not be read", "would replace the whole condition"):
        assert script.index(text) < script.index("New-DlpCompliancePolicy")


def test_audit_connection_is_opt_in() -> None:
    off = dlp.build_status_script(_definition(), Path("r"))
    on = dlp.build_status_script(_definition(), Path("r"), connect_audit=True)
    assert "$ConnectAudit = $false" in off
    assert "$ConnectAudit = $true" in on


def test_fill_is_single_pass() -> None:
    out = dlp._fill("a=@@A@@ b=@@B@@ c=@@C@@", {"A": "@@B@@", "B": "x"})
    assert out == "a=@@B@@ b=x c=@@C@@"
