"""Behaviour tests for the PowerShell that scripts/demo_deploy/dlp.py generates.

The generated apply script runs in pwsh with every module and Purview command
replaced by a stub, so nothing reaches a network. Skipped where pwsh is missing.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from typing import TYPE_CHECKING, Any

import pytest

from scripts.demo_deploy import dlp

if TYPE_CHECKING:
    from pathlib import Path

PWSH = shutil.which("pwsh")
pytestmark = pytest.mark.skipif(PWSH is None, reason="pwsh is not installed")

WS = "11111111-2222-3333-4444-555555555555"
OTHER_WS = "99999999-8888-7777-6666-555555555555"
CARD = "Credit Card Number"
SSN = "U.S. Social Security Number (SSN)"
EXTRA = "Demo synthetic person ID"

# Functions win over cmdlets in PowerShell, so these replace the real commands.
STUBS = r"""
param([string]$Script, [string]$State, [string]$Calls)
$live = Get-Content -LiteralPath $State -Raw | ConvertFrom-Json -AsHashtable
$stubPolicies = @($live.policies)
$stubRules = @($live.rules)
function Write-Call($name, $bound) {
    $row = [ordered]@{ cmd = $name; params = @($bound.Keys | Sort-Object); target = [string]($bound['Identity'] ?? $bound['Name']) }
    Add-Content -LiteralPath $Calls -Value ($row | ConvertTo-Json -Compress)
    if ($live.failOn -eq $name) { throw 'stub failure' }
}
function Get-Module { 'present' }
function Import-Module { }
function Connect-IPPSSession { }
function Connect-ExchangeOnline { }
function Disconnect-ExchangeOnline { }
function Get-DlpCompliancePolicy { $stubPolicies }
function Search-UnifiedAuditLog { param($StartDate, $EndDate, $FreeText, $RecordType, $ResultSize) if ($RecordType) { $live.audit | Where-Object { $_.RecordType -eq $RecordType } } else { $live.audit | Where-Object { $_.AuditData.Contains($FreeText) } } }
function Get-DlpComplianceRule { param($Policy) $stubRules | Where-Object { $_.ParentPolicyName -ceq $Policy } }
function New-DlpCompliancePolicy { param($Name, $Comment, $PowerBIDlpLocation, $Mode) Write-Call 'New-DlpCompliancePolicy' $PSBoundParameters }
function Set-DlpCompliancePolicy { param($Identity, $Mode, $Comment, $AddPowerBIDlpLocation, $RemovePowerBIDlpLocation) Write-Call 'Set-DlpCompliancePolicy' $PSBoundParameters }
function New-DlpComplianceRule { param($Name, $Policy, $ContentContainsSensitiveInformation, $NotifyUser, $NotifyPolicyTipCustomText, $GenerateAlert, $BlockAccess) Write-Call 'New-DlpComplianceRule' $PSBoundParameters }
function Set-DlpComplianceRule { param($Identity, $ContentContainsSensitiveInformation, $NotifyPolicyTipCustomText, $GenerateAlert, $BlockAccess) Write-Call 'Set-DlpComplianceRule' $PSBoundParameters }
. $Script
exit $LASTEXITCODE
"""


def _policy(**kw: Any) -> dict[str, Any]:
    base = {
        "Name": dlp.DEMO_POLICY_NAME,
        "Comment": "written by hand in the portal",
        "Mode": "Enable",
        "PowerBIDlpLocation": [{"Name": WS, "DisplayName": WS}],
    }
    return base | kw


def _advanced(*names: str, operator: str = "Or") -> str:
    """The JSON shape a portal-built rule has in AdvancedRule."""
    groups = [
        {
            "Name": "Default",
            "Operator": operator,
            "Sensitivetypes": [{"Name": n, "Mincount": 1} for n in names],
        }
    ]
    condition = {
        "ConditionName": "ContentContainsSensitiveInformation",
        "Value": [{"Groups": groups, "Operator": "And"}],
    }
    return json.dumps(
        {"Version": "1.0", "Condition": {"SubConditions": [condition]}}, indent=2
    )


def _rule(**kw: Any) -> dict[str, Any]:
    base = {
        "Name": "live rule",
        "ParentPolicyName": dlp.DEMO_POLICY_NAME,
        "AdvancedRule": _advanced(CARD, SSN, EXTRA),
        "ContentContainsSensitiveInformation": None,
        "NotifyPolicyTipCustomText": "hand-written tip",
        "GenerateAlert": ["true"],
        "BlockAccess": False,
        "Disabled": False,
    }
    return base | kw


def _simple(*names: str) -> dict[str, Any]:
    return _rule(
        AdvancedRule=None,
        ContentContainsSensitiveInformation=[{"name": n} for n in names],
    )


class Run:
    def __init__(self, tmp: Path, live: dict[str, Any], overwrite: bool) -> None:
        script, result, state = tmp / "apply.ps1", tmp / "r.json", tmp / "state.json"
        calls, stubs = tmp / "calls.jsonl", tmp / "stubs.ps1"
        self.snapshot = tmp / "snap" / "s.json"
        definition = dlp.DlpDefinition(workspace_id=WS)
        script.write_text(
            dlp.build_apply_script(definition, result, self.snapshot, overwrite),
            encoding="utf-8",
        )
        stubs.write_text(STUBS, encoding="utf-8")
        state.write_text(json.dumps(live), encoding="utf-8")
        assert PWSH is not None
        done = subprocess.run(
            [
                PWSH,
                "-NoProfile",
                "-File",
                str(stubs),
                str(script),
                str(state),
                str(calls),
            ],
            capture_output=True,
            text=True,
            timeout=120,
            check=False,
        )
        self.code = done.returncode
        self.result = json.loads(result.read_text(encoding="utf-8-sig"))
        self.status = self.result["status"]
        self.calls = (
            [json.loads(x) for x in calls.read_text(encoding="utf-8").splitlines()]
            if calls.is_file()
            else []
        )
        self.report = dlp.report_apply(self.result, definition)


def _live(*rules: dict[str, Any], **policy: Any) -> dict[str, Any]:
    foreign = _policy(Name="Someone else's policy", Comment="not ours")
    return {"policies": [foreign, _policy(**policy)], "rules": list(rules)}


@pytest.mark.parametrize("overwrite", [False, True])
@pytest.mark.parametrize(
    "rule",
    [
        _rule(),
        _simple(CARD, SSN),
        _simple(CARD, SSN, EXTRA),
        _simple("Credit card number", SSN),
    ],
    ids=["portal-built", "simple", "simple-extra-type", "other-case"],
)
def test_matching_rule_is_never_written(
    tmp_path: Path, rule: dict[str, Any], overwrite: bool
) -> None:
    run = Run(tmp_path, _live(rule), overwrite)
    assert (run.status, run.code, run.calls) == ("no-change", 0, [])
    assert run.report == dlp.EXIT_OK
    assert (
        dlp.diff_state(run.result["before"], dlp.DlpDefinition(workspace_id=WS)) == []
    )
    assert run.snapshot.is_file()


@pytest.mark.parametrize(
    ("live", "status", "code"),
    [
        (
            _live(_rule(ParentPolicyName="Mine?"), Name="Mine?", Comment="hand-made"),
            "changed",  # a policy with another name is left alone; ours is created
            0,
        ),
        (_live(_rule(), PowerBIDlpLocation=["All"]), "refused", 1),
        (_live(_rule(), PowerBIDlpLocation=[]), "scope-unknown", 5),
        (_live(_rule(), PowerBIDlpLocation=["My workspace"]), "scope-unknown", 5),
        (_live(_rule(), _rule(Name="second")), "refused", 1),
        (_live(_rule(AdvancedRule="not json")), "refused", 1),
        (
            _live(_rule(AdvancedRule=_advanced(CARD, SSN, operator="Not"))),
            "refused",
            1,
        ),
        (_live(_rule(AdvancedRule=_advanced(CARD, EXTRA))), "refused", 1),
        (_live(_simple(CARD, EXTRA)), "refused", 1),
        (_live(_rule(Disabled=True)), "refused", 1),
    ],
    ids=[
        "foreign-policy",
        "tenant-wide",
        "empty-scope",
        "name-only-scope",
        "two-rules",
        "unreadable-types",
        "negated-types",
        "portal-built-lacks-type",
        "simple-lacks-type",
        "disabled-rule",
    ],
)
def test_guards_hold_even_with_overwrite(
    tmp_path: Path, live: dict[str, Any], status: str, code: int
) -> None:
    run = Run(tmp_path, live, overwrite=True)
    assert (run.status, run.code) == (status, code)
    assert run.snapshot.is_file()
    if status == "changed":
        assert all(c["cmd"].startswith("New-") for c in run.calls)
        assert run.calls[0]["target"] == dlp.DEMO_POLICY_NAME
    else:
        assert run.calls == []
        assert run.report != dlp.EXIT_OK


@pytest.mark.parametrize(
    "advanced",
    ["not json", _advanced(CARD, SSN, operator="Not")],
    ids=["does-not-parse", "negated"],
)
@pytest.mark.parametrize(
    "simple", [None, [{"name": CARD}, {"name": SSN}]], ids=["alone", "with-simple"]
)
def test_unreadable_advanced_rule_is_refused_and_not_called_lacking(
    tmp_path: Path, advanced: str, simple: list[dict[str, str]] | None
) -> None:
    # #256: with the types also in the simple condition the rule looked readable,
    # so a block difference was written to a rule nobody could read.
    rule = _rule(
        AdvancedRule=advanced,
        ContentContainsSensitiveInformation=simple,
        BlockAccess=True,
    )
    run = Run(tmp_path, _live(rule), overwrite=True)
    assert (run.status, run.code, run.calls) == ("refused", 1, [])
    assert "could not be read" in run.result["reason"]
    assert run.result["before"]["rules"][0]["unreadable"] is True
    diffs = dlp.diff_state(run.result["before"], dlp.DlpDefinition(workspace_id=WS))
    assert any("could not be read: refused" in x for x in diffs)
    assert not any("lacks" in x for x in diffs)


def test_readable_rule_is_not_flagged_unreadable(tmp_path: Path) -> None:
    run = Run(tmp_path, _live(_rule()), overwrite=False)
    assert run.result["before"]["rules"][0]["unreadable"] is False


def test_policy_with_our_configured_name_but_no_marker_is_refused(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # The operator points the tool at a policy this repo did not create.
    live = _live(_rule())
    monkeypatch.setattr(
        dlp, "DEMO_POLICY_NAME", "the name this repo uses", raising=True
    )
    run = Run(tmp_path, live, overwrite=True)
    assert (run.status, run.code, run.calls) == ("refused", 1, [])


@pytest.mark.parametrize(
    ("live", "cmd", "params"),
    [
        (
            _live(_rule(BlockAccess=True)),
            "Set-DlpComplianceRule",
            ["BlockAccess", "Identity"],
        ),
        (
            _live(_rule(), Mode="TestWithNotifications"),
            "Set-DlpCompliancePolicy",
            ["Identity", "Mode"],
        ),
        (
            _live(_rule(), PowerBIDlpLocation=[{"Name": WS}, {"Name": OTHER_WS}]),
            "Set-DlpCompliancePolicy",
            ["Identity", "RemovePowerBIDlpLocation"],
        ),
    ],
    ids=["block", "mode", "extra-workspace"],
)
def test_difference_needs_overwrite_and_sends_only_that_field(
    tmp_path: Path, live: dict[str, Any], cmd: str, params: list[str]
) -> None:
    first, second = tmp_path / "a", tmp_path / "b"
    first.mkdir()
    second.mkdir()
    stopped = Run(first, live, overwrite=False)
    assert (stopped.status, stopped.code, stopped.calls) == ("needs-overwrite", 4, [])
    run = Run(second, live, overwrite=True)
    assert [(c["cmd"], c["params"]) for c in run.calls] == [(cmd, params)]


def test_missing_rule_is_not_created_without_overwrite(tmp_path: Path) -> None:
    run = Run(tmp_path, _live(), overwrite=False)
    assert (run.status, run.code, run.calls) == ("needs-overwrite", 4, [])


def test_partial_failure_keeps_the_record(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    live = {"policies": [], "rules": [], "failOn": "New-DlpComplianceRule"}
    run = Run(tmp_path, live, overwrite=False)
    assert (run.status, run.code) == ("error", 1)
    assert run.result["changes"] == ["created policy"]
    assert run.result["partial"] is True
    assert "PARTIAL RUN" in capsys.readouterr().out


def test_status_finds_rule_matches_that_do_not_name_the_policy(tmp_path: Path) -> None:
    script, result, state = (tmp_path / n for n in ("s.ps1", "r.json", "state.json"))
    calls, stubs = tmp_path / "calls.jsonl", tmp_path / "stubs.ps1"
    script.write_text(
        dlp.build_status_script(dlp.DlpDefinition(workspace_id=WS), result),
        encoding="utf-8",
    )
    match = {"RecordType": "PowerBIDlp", "Operations": "DlpRuleMatch"}
    live = _live(_rule()) | {
        "audit": [
            {
                "RecordType": "SecurityComplianceCenterEOPCmdlet",
                "Operations": "Get-DlpComplianceRule",
                "AuditData": dlp.DEMO_POLICY_NAME,
            },
            match | {"AuditData": f"workspace {WS}"},
            match | {"AuditData": f"workspace {OTHER_WS}"},
            match
            | {"AuditData": json.dumps({"WorkspaceId": WS, "ItemName": "over_model"})},
        ]
    }
    stubs.write_text(STUBS, encoding="utf-8")
    state.write_text(json.dumps(live), encoding="utf-8")
    assert PWSH is not None
    argv = [PWSH, "-NoProfile", "-File", *map(str, (stubs, script, state, calls))]
    done = subprocess.run(argv, capture_output=True, timeout=120, check=False)
    assert done.returncode == 0
    audit = json.loads(result.read_text(encoding="utf-8-sig"))["audit"]
    assert audit["count"] == 1
    found = audit["dlp_matches"]
    assert (found["count"], found["tenant_count"]) == (2, 3)
    assert found["records"][0]["operation"] == "DlpRuleMatch"
    # Plain-text AuditData names no item; JSON AuditData gives the item name.
    assert [r["item"] for r in found["records"]] == ["", "over_model"]
    assert not calls.exists()
