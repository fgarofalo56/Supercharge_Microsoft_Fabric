"""The one demo DLP policy in Microsoft Purview: plan, apply, status.

Run as ``python -m scripts.demo_deploy.dlp plan|apply|status``.

The policy and its rule live in one data structure (``DlpDefinition``) that
matches the policy created by hand on the isolated demo workspace: scoped to that
workspace only, detecting Credit Card Number (medium confidence) and U.S. Social
Security Number, with a policy tip and an alert and no restriction or blocking.

* ``plan`` (the default) makes no network call and starts no process. It writes the
  PowerShell it would run under ``temp/demo_deploy/dlp/`` and prints it.
* ``apply`` refuses without ``--apply``. With it, one Security & Compliance
  PowerShell session reads the current policy and rule, writes a timestamped
  rollback snapshot (atomic, never overwritten) under
  ``temp/demo_deploy/state/dlp``, compares with the definition and reads back.
  An existing policy or rule that differs is printed (live and wanted value per
  field) and left alone, exit code 4, unless ``--overwrite-rule`` is also given;
  then only the differing parameters are passed. A scope read-back with no
  workspace ids stops the run (exit code 5). Tip text and alert recipients of an
  existing rule are compared only when set under ``dlp:`` in the local config.
* ``status`` runs only ``Get-DlpCompliancePolicy``, ``Get-DlpComplianceRule``, an
  alert read when the module has one, and, with ``--audit``,
  ``Search-UnifiedAuditLog``. Each DLP rule match is printed with the item it was
  on when the audit record names one. No cmdlet that changes anything is in its
  script.

Safety rules:

* The scope is always ``-PowerBIDlpLocation`` with the one isolated workspace id.
  ``All``, an empty scope and anything that is not a GUID are refused.
* The tool changes a policy only when it is the exact demo policy name or its
  comment carries the repo marker. A policy that is neither is refused.
* A live rule whose ``AdvancedRule`` does not parse or holds a negated condition is
  marked ``unreadable`` and refused, with or without ``--overwrite-rule``.
* The sign-in is interactive (``Connect-IPPSSession -DisableWAM``, browser). No
  credential is read, written or passed. Scripts run from a ``.ps1`` file through
  a subprocess with an argument list; results come back as a JSON file. The
  session is always disconnected in a ``finally`` block.
* The isolated workspace id is not in the repo. It comes from ``--workspace-id``,
  ``DEMO_DLP_WORKSPACE_ID``, ``dlp.workspace_id`` in ``temp/governance.local.yaml``
  (the file ``governance.py`` uses), or the deploy state record of the isolated
  use case. The tip text, rule name (otherwise discovered from the live policy),
  alert recipients and mode can be set under ``dlp:`` in that same file.

Endorsement (promote or certify) has no API path here: Microsoft Learn documents
it as portal steps only, so it stays a checklist step in ``governance.py``.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import TYPE_CHECKING, Any

import yaml

from . import governance as gov
from .manifest import REPO_ROOT
from .state import STATE_DIR, ci_mask

if TYPE_CHECKING:
    from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

EXIT_OK = 0
EXIT_FAILED = 1
EXIT_USAGE = 2
EXIT_MISSING_TOOL = 3
EXIT_NEEDS_OVERWRITE = 4  # live policy or rule differs; nothing was changed
EXIT_SCOPE_UNKNOWN = 5  # scope read-back has no workspace ids; nothing was changed

DEMO_POLICY_NAME = "Demo - over-wide model detection (isolated workspace)"
# Not stated anywhere about the live policy: this is the name used only when the
# policy has no rule yet. An existing rule's name is discovered and kept.
DEFAULT_RULE_NAME = "Demo - over-wide model detection rule"
MARKER = "[managed-by: scripts/demo_deploy/dlp.py]"
ISOLATED_USE_CASE = "public-health-overwide-antipattern"
DEFAULT_TIP_TEXT = (
    "This item contains sensitive information. It is synthetic demo data in an "
    "isolated workspace; do not share it."
)
ENV_WORKSPACE_ID = "DEMO_DLP_WORKSPACE_ID"
SCRIPT_DIR = REPO_ROOT / "temp" / "demo_deploy" / "dlp"
SNAPSHOT_DIR = STATE_DIR / "dlp"
GUID_RE = re.compile(
    r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$"
)
INSTALL_HELP = (
    "Install PowerShell 7 (winget install Microsoft.PowerShell) and the module with "
    "'Install-Module ExchangeOnlineManagement -Scope CurrentUser' in pwsh."
)


class DlpError(RuntimeError):
    """The tool cannot proceed; the message is safe to print."""


# --------------------------------------------------------------------- definition
@dataclass(frozen=True)
class SensitiveType:
    name: str
    min_count: int = 1
    min_confidence: int = 75  # Purview "medium"
    max_confidence: int = 100


@dataclass(frozen=True)
class DlpDefinition:
    """Everything the tool manages: one policy and its one rule."""

    workspace_id: str
    policy_name: str = DEMO_POLICY_NAME
    mode: str = "Enable"
    rule_name: str | None = None  # None: keep the live rule's name, else the default
    sensitive_types: tuple[SensitiveType, ...] = (
        SensitiveType("Credit Card Number"),
        SensitiveType("U.S. Social Security Number (SSN)"),
    )
    # None means "the operator did not configure it": the repo cannot know the live
    # rule's tip text or alert recipients, so they are never compared or overwritten.
    # The defaults below are used only when the rule is created.
    tip_text: str | None = None
    alert_recipients: tuple[str, ...] | None = None
    notify_user: tuple[str, ...] = ("Owner",)  # creation only, never compared
    block_access: bool = False  # the live rule restricts nothing

    @property
    def new_rule_tip(self) -> str:
        return self.tip_text if self.tip_text is not None else DEFAULT_TIP_TEXT

    @property
    def new_rule_alert(self) -> tuple[str, ...]:
        return (
            self.alert_recipients
            if self.alert_recipients is not None
            else ("SiteAdmin",)
        )

    @property
    def comment(self) -> str:
        return f"Synthetic-data DLP demo, isolated workspace only. {MARKER}"

    @property
    def sit_names(self) -> list[str]:
        """Names for comparison, without the " (SSN)" suffix (the reader drops it)."""
        return sorted({s.name.removesuffix(" (SSN)") for s in self.sensitive_types})


def validate_scope(workspace_id: str | None) -> str:
    """The isolated workspace GUID (lower case); never ``All`` or empty."""
    value = (workspace_id or "").strip()
    if not value:
        raise DlpError("the policy scope is empty; a workspace id is required")
    if not GUID_RE.match(value):
        raise DlpError(
            "the policy scope must be one workspace GUID (tenant-wide scopes such "
            "as 'All' are refused)"
        )
    return value.lower()


def is_managed(name: str, comment: str) -> bool:
    """A policy this tool may change: the exact demo name, or our marker in the comment."""
    return name == DEMO_POLICY_NAME or MARKER in (comment or "")


# -------------------------------------------------------------------- config load
@dataclass
class Settings:
    workspace_id: str | None = None
    tip_text: str | None = None
    rule_name: str | None = None
    alert_recipients: list[str] = field(default_factory=list)
    mode: str | None = None
    policy_name: str | None = None


def _state_workspace_id() -> str | None:
    """The isolated workspace id recorded by a deploy, when exactly one is."""
    found: set[str] = set()
    for path in sorted(STATE_DIR.glob("*.json")) if STATE_DIR.is_dir() else []:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        workspaces = data.get("workspaces") if isinstance(data, dict) else None
        for ws in (workspaces or {}).values():
            if (
                isinstance(ws, dict)
                and ws.get("source") == f"usecase:{ISOLATED_USE_CASE}"
                and ws.get("id")
            ):
                found.add(str(ws["id"]).lower())
    if len(found) > 1:
        raise DlpError(
            "more than one isolated workspace id is recorded in the deploy state; "
            "pass --workspace-id"
        )
    return next(iter(found), None)


def load_settings(cli_workspace_id: str | None = None) -> Settings:
    s = Settings()
    path = gov.LOCAL_PATH
    if path.is_file():
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        block = data.get("dlp") or {}
        s.workspace_id = block.get("workspace_id")
        s.tip_text = block.get("tip_text")
        s.rule_name = block.get("rule_name")
        s.alert_recipients = [str(x) for x in block.get("alert_recipients") or []]
        s.mode = block.get("mode")
        s.policy_name = block.get("policy_name")
    env = os.environ.get(ENV_WORKSPACE_ID)
    if env:
        s.workspace_id = env
    if cli_workspace_id:
        s.workspace_id = cli_workspace_id
    if not s.workspace_id:
        s.workspace_id = _state_workspace_id()
    ci_mask(s.workspace_id)
    return s


def build_definition(settings: Settings) -> DlpDefinition:
    ws = validate_scope(settings.workspace_id)
    kwargs: dict[str, Any] = {"workspace_id": ws}
    if settings.tip_text:
        kwargs["tip_text"] = settings.tip_text
    if settings.rule_name:
        kwargs["rule_name"] = settings.rule_name
    if settings.alert_recipients:
        kwargs["alert_recipients"] = tuple(settings.alert_recipients)
    if settings.mode:
        kwargs["mode"] = settings.mode
    if settings.policy_name:
        kwargs["policy_name"] = settings.policy_name
    return DlpDefinition(**kwargs)


# ----------------------------------------------------------------------- quoting
_SINGLE_QUOTES = "'\u2018\u2019\u201a\u201b"


def ps_quote(value: str) -> str:
    """A PowerShell single-quoted literal. PowerShell treats the curly single
    quotes as quotes too, so each of them is doubled as well."""
    if "\x00" in value:
        raise DlpError("a NUL character cannot be put in a PowerShell string")
    return "'" + "".join(c + c if c in _SINGLE_QUOTES else c for c in value) + "'"


def ps_list(values: list[str] | tuple[str, ...]) -> str:
    return "@(" + ", ".join(ps_quote(v) for v in values) + ")"


def _sit_literal(sits: tuple[SensitiveType, ...]) -> str:
    parts = [
        "@{"
        f"Name={ps_quote(s.name)}; minCount={ps_quote(str(s.min_count))}; "
        f"minConfidence={ps_quote(str(s.min_confidence))}; "
        f"maxConfidence={ps_quote(str(s.max_confidence))}"
        "}"
        for s in sits
    ]
    return "@(" + ", ".join(parts) + ")"


# ----------------------------------------------------------------- state and diff
def desired_state(d: DlpDefinition) -> dict[str, Any]:
    return {
        "policy": {
            "name": d.policy_name,
            "mode": d.mode,
            "locations": [d.workspace_id],
        },
        "rule": {
            "name": d.rule_name,
            "sits": d.sit_names,
            "tip": d.tip_text,
            "alert": (
                None
                if d.alert_recipients is None
                else sorted(a.lower() for a in d.alert_recipients)
            ),
            "block": d.block_access,
        },
    }


def diff_state(current: dict[str, Any] | None, d: DlpDefinition) -> list[str]:
    """Human-readable differences between a read state and the definition.

    ``current`` is ``{"policy": {...}|None, "rules": [...]}`` as the scripts write it.
    An empty list means no change is needed.
    """
    want = desired_state(d)
    cur = current or {}
    policy = cur.get("policy")
    rules = cur.get("rules") or []
    out: list[str] = []
    if not policy:
        out.append(f"policy '{d.policy_name}' does not exist: it would be created")
    else:
        if str(policy.get("mode", "")).lower() != d.mode.lower():
            out.append(f"policy mode: {policy.get('mode')!r} -> {d.mode!r}")
        if not is_managed(str(policy.get("name", "")), str(policy.get("comment", ""))):
            out.append("policy comment lacks the repo marker: it would be added")
        if policy.get("allScope"):
            out.append(
                "policy scope is tenant-wide ('All'): refused, fix in the portal"
            )
        if policy.get("scopeUnknown"):
            out.append(
                "policy scope is unknown: the read-back has no workspace ids "
                f"({policy.get('locationsRaw')!r}); nothing is changed"
            )
        locs = sorted(str(x).lower() for x in policy.get("locations") or [])
        if locs != want["policy"]["locations"]:
            out.append(f"policy scope: {locs} -> {want['policy']['locations']}")
    if len(rules) > 1:
        out.append(f"{len(rules)} rules on the policy: refused, expected one")
    elif not rules:
        out.append("rule does not exist: it would be created")
    else:
        rule = rules[0]
        w = want["rule"]
        sits = sorted(str(x) for x in rule.get("sits") or [])
        have = {x.lower() for x in sits}
        missing = [x for x in w["sits"] if x.lower() not in have]
        if rule.get("unreadable"):
            # Not the same as "has none of the types": the live condition is unknown.
            out.append(
                "rule condition could not be read: refused, check the rule in the portal"
            )
        elif missing:
            out.append(f"rule sensitive info types: {sits} lacks {missing}")
        if rule.get("disabled"):
            out.append("rule is disabled: refused, enable it in the portal")
        if w["tip"] is not None and str(rule.get("tip", "")) != w["tip"]:
            out.append("rule policy tip text differs")
        alert = sorted(str(x).lower() for x in rule.get("alert") or [])
        if w["alert"] is not None and alert != w["alert"]:
            out.append(f"rule alert recipients: {alert} -> {w['alert']}")
        if bool(rule.get("block")) != w["block"]:
            out.append(f"rule block access: {rule.get('block')} -> {w['block']}")
    return out


# ---------------------------------------------------------------------- scripts
_HEADER = r"""# Generated by scripts/demo_deploy/dlp.py. Do not edit; regenerate with the tool.
# Interactive browser sign-in by the operator. No credential is stored or passed.
$ErrorActionPreference = 'Stop'
$ResultPath = @@RESULT@@
$exitCode = 1
$connected = $false
$changes = New-Object System.Collections.ArrayList
$result = [ordered]@{ status = 'error'; reason = ''; module_required = 'ExchangeOnlineManagement' }
function Save-Result {
    $dir = Split-Path -Parent $ResultPath
    if ($dir) { New-Item -ItemType Directory -Force -Path $dir | Out-Null }
    ($result | ConvertTo-Json -Depth 10) | Set-Content -LiteralPath $ResultPath -Encoding UTF8
}
function ConvertTo-Guids($value) {
    if ($null -eq $value) { return @() }
    $text = ConvertTo-Json -InputObject $value -Compress -Depth 4
    $guid = '[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}'
    @([regex]::Matches($text, $guid) | ForEach-Object { $_.Value.ToLowerInvariant() } | Sort-Object -Unique)
}
function Test-AllLocation($value) {
    if ($null -eq $value) { return $false }
    $text = ConvertTo-Json -InputObject $value -Compress -Depth 4
    return ($text -match '(?i)"all"')
}
function Test-UnknownScope($value) {
    # True when the read-back is empty or has an entry that carries no workspace
    # GUID (for example display names): the scope cannot be compared, so nothing
    # is changed. Only called for a policy that exists.
    if (@(@($value) | Where-Object { $_ }).Count -eq 0) { return $true }
    $guid = '[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}'
    foreach ($item in @($value)) {
        if ($null -eq $item) { continue }
        $text = ConvertTo-Json -InputObject $item -Compress -Depth 4
        if ($text -notmatch $guid) { return $true }
    }
    return $false
}
function Get-PolicyState($p) {
    [ordered]@{
        name = [string]$p.Name
        comment = [string]$p.Comment
        mode = [string]$p.Mode
        locations = @(ConvertTo-Guids $p.PowerBIDlpLocation)
        locationsRaw = (ConvertTo-Json -InputObject @($p.PowerBIDlpLocation) -Compress -Depth 4)
        allScope = [bool](Test-AllLocation $p.PowerBIDlpLocation)
        scopeUnknown = [bool](Test-UnknownScope $p.PowerBIDlpLocation)
    }
}
function Get-AdvancedSitNames($node) {
    # Walks the AdvancedRule JSON and returns every name under "Sensitivetypes".
    if ($null -eq $node -or $node -is [string] -or $node -is [ValueType]) { return }
    if ($node -is [System.Collections.IEnumerable]) {
        foreach ($x in $node) { Get-AdvancedSitNames $x }
        return
    }
    foreach ($prop in $node.PSObject.Properties) {
        if ($prop.Name -ieq 'Sensitivetypes') {
            foreach ($s in @($prop.Value)) { if ($s.Name) { [string]$s.Name } }
        } else { Get-AdvancedSitNames $prop.Value }
    }
}
function Test-UnreadableRule($rule) {
    # True when AdvancedRule is set but says nothing usable about what the rule
    # detects: it does not parse, or it holds a negated condition.
    $advanced = [string]$rule.AdvancedRule
    if (-not $advanced) { return $false }
    if ($advanced -match '(?i)"Operator"\s*:\s*"Not"') { return $true }
    try { $null = $advanced | ConvertFrom-Json } catch { return $true }
    return $false
}
function Get-SitNames($rule) {
    $names = @()
    $advanced = [string]$rule.AdvancedRule
    if ($advanced -and -not (Test-UnreadableRule $rule)) {
        foreach ($n in @(Get-AdvancedSitNames ($advanced | ConvertFrom-Json))) {
            $names += ($n -replace ' \(SSN\)$', '').Trim()
        }
    }
    foreach ($entry in @($rule.ContentContainsSensitiveInformation)) {
        if ($null -eq $entry) { continue }
        $n = ''
        if ($entry -is [System.Collections.IDictionary]) {
            foreach ($k in @($entry.Keys)) { if ([string]$k -ieq 'name') { $n = [string]$entry[$k] } }
        } elseif ($entry.PSObject.Properties['Name']) {
            $n = [string]$entry.Name
        }
        if ($n) { $names += ($n -replace ' \(SSN\)$', '').Trim() }
    }
    @($names | Sort-Object -Unique)
}
function Get-RuleState($r) {
    [ordered]@{
        name = [string]$r.Name
        policy = [string]$r.ParentPolicyName
        sits = @(Get-SitNames $r)
        unreadable = [bool](Test-UnreadableRule $r)
        advanced = [bool]([string]$r.AdvancedRule)
        disabled = [bool]$r.Disabled
        tip = [string]$r.NotifyPolicyTipCustomText
        alert = @(@($r.GenerateAlert) | Where-Object { $_ } | ForEach-Object { ([string]$_).ToLowerInvariant() } | Sort-Object -Unique)
        block = [bool]$r.BlockAccess
    }
}
"""

_BODY_OPEN = r"""
try {
    if (-not (Get-Module -ListAvailable -Name ExchangeOnlineManagement)) {
        $result.status = 'module-missing'
        $result.reason = 'ExchangeOnlineManagement is not installed'
        Save-Result
        $exitCode = 3
    } else {
        Import-Module ExchangeOnlineManagement
        Connect-IPPSSession -DisableWAM
        $connected = $true
"""

_BODY_CLOSE = r"""    }
} catch {
    $result.status = 'error'
    $result.reason = $_.Exception.Message
    # Whatever was changed before the failure stays in the result.
    $result.changes = @($changes)
    $result.partial = ($changes.Count -gt 0)
    Save-Result
    $exitCode = 1
} finally {
    if ($connected) {
        try { Disconnect-ExchangeOnline -Confirm:$false | Out-Null } catch { }
    }
}
exit $exitCode
"""

_APPLY_BODY = r"""
        $PolicyName = @@POLICY_NAME@@
        $DemoName = @@DEMO_NAME@@
        $Marker = @@MARKER@@
        $Comment = @@COMMENT@@
        $Mode = @@MODE@@
        $WorkspaceId = @@WORKSPACE@@
        $DefaultRuleName = @@RULE_NAME@@
        $WantSits = @@WANT_SITS@@
        $SitSpec = @@SIT_SPEC@@
        $Tip = @@TIP@@
        $WantAlert = @@ALERT@@
        $NotifyUser = @@NOTIFY@@
        $CompareTip = @@COMPARE_TIP@@
        $CompareAlert = @@COMPARE_ALERT@@
        $Overwrite = @@OVERWRITE@@
        $SnapshotPath = @@SNAPSHOT@@

        # 1. Read (read-only cmdlets).
        $all = @(Get-DlpCompliancePolicy)
        $cur = @($all | Where-Object { $_.Name -ceq $PolicyName }) | Select-Object -First 1
        $others = @($all | Where-Object { $_.Name -cne $PolicyName } | ForEach-Object {
            [ordered]@{ name = [string]$_.Name; comment = [string]$_.Comment; locations = @(ConvertTo-Guids $_.PowerBIDlpLocation) }
        })
        $curState = $null
        $rules = @()
        if ($cur) {
            $curState = Get-PolicyState $cur
            $rules = @(Get-DlpComplianceRule -Policy $PolicyName)
        }
        $ruleStates = @($rules | ForEach-Object { Get-RuleState $_ })

        # 2. Snapshot first: atomic (temp file, then a move that fails if the target exists).
        $snapshot = [ordered]@{
            taken_utc = (Get-Date).ToUniversalTime().ToString('o')
            policy_name = $PolicyName
            policy = $curState
            rules = $ruleStates
            other_policies = $others
            policy_raw = $cur
            rules_raw = $rules
        }
        $snapDir = Split-Path -Parent $SnapshotPath
        New-Item -ItemType Directory -Force -Path $snapDir | Out-Null
        $tmp = Join-Path $snapDir ('snapshot.' + [guid]::NewGuid().ToString('N') + '.tmp')
        ($snapshot | ConvertTo-Json -Depth 6) | Set-Content -LiteralPath $tmp -Encoding UTF8
        [System.IO.File]::Move($tmp, $SnapshotPath)
        $result.snapshot = $SnapshotPath
        $result.before = [ordered]@{ policy = $curState; rules = $ruleStates; other_policies = $others }

        # 3. Refusals, before any change.
        $refusal = ''
        $refusalStatus = 'refused'
        $refusalCode = 1
        if ($cur) {
            $managed = ($cur.Name -ceq $DemoName) -or ([string]$cur.Comment).Contains($Marker)
            if (-not $managed) { $refusal = 'the policy was not created by this repo (name and comment do not mark it)' }
            elseif ($curState.allScope) { $refusal = 'the live policy is scoped tenant-wide; narrow it in the portal' }
            elseif ($curState.scopeUnknown) {
                $refusal = 'the live policy scope did not come back as workspace ids, so it cannot be compared: nothing was changed. Read back: ' + $curState.locationsRaw
                $refusalStatus = 'scope-unknown'
                $refusalCode = 5
            }
            elseif ($rules.Count -gt 1) { $refusal = 'the policy has more than one rule; expected one' }
            elseif ($rules.Count -eq 1) {
                $liveSits = @($ruleStates[0].sits)
                $missing = @($WantSits | Where-Object { $liveSits -notcontains $_ })
                if ($ruleStates[0].unreadable -or $liveSits.Count -eq 0) { $refusal = 'the sensitive info types of the live rule could not be read; check the rule in the portal' }
                elseif ($missing.Count -gt 0) { $refusal = 'the live rule lacks: ' + ($missing -join ', ') + '; add them in the portal, because this tool would replace the whole condition' }
                elseif ($ruleStates[0].disabled) { $refusal = 'the live rule is disabled; enable it in the portal' }
            }
        }
        if ($refusal) {
            $result.status = $refusalStatus
            $result.reason = $refusal
            $result.changes = @()
            Save-Result
            $exitCode = $refusalCode
        } else {
            # 4. Work out what differs on objects that already exist. Only these
            # parameters are ever passed to the Set- cmdlets.
            $diffs = New-Object System.Collections.ArrayList
            $policySet = @{ Identity = $PolicyName }
            $ruleSet = $null
            if ($cur) {
                if ($curState.mode -ine $Mode) {
                    $policySet.Mode = $Mode
                    [void]$diffs.Add([ordered]@{ field = 'policy mode'; live = $curState.mode; wanted = $Mode })
                }
                if (($cur.Name -cne $DemoName) -and -not $curState.comment.Contains($Marker)) {
                    $policySet.Comment = (($curState.comment + ' ' + $Marker).Trim())
                    [void]$diffs.Add([ordered]@{ field = 'policy comment (repo marker added)'; live = $curState.comment; wanted = $policySet.Comment })
                }
                if (-not ($curState.locations -contains $WorkspaceId)) {
                    $policySet.AddPowerBIDlpLocation = @($WorkspaceId)
                    [void]$diffs.Add([ordered]@{ field = 'policy scope (workspace added)'; live = ($curState.locations -join ', '); wanted = $WorkspaceId })
                }
                $extra = @($curState.locations | Where-Object { $_ -ne $WorkspaceId })
                if ($extra.Count -gt 0) {
                    $policySet.RemovePowerBIDlpLocation = $extra
                    [void]$diffs.Add([ordered]@{ field = 'policy scope (other workspaces removed)'; live = ($extra -join ', '); wanted = '(removed)' })
                }
                if ($rules.Count -eq 0) {
                    [void]$diffs.Add([ordered]@{ field = 'rule (missing)'; live = '(none)'; wanted = $DefaultRuleName })
                }
                if ($rules.Count -eq 1) {
                    $rs = $ruleStates[0]
                    $ruleSet = @{ Identity = $rs.name }
                    if ($CompareTip -and ($rs.tip -cne $Tip)) {
                        $ruleSet.NotifyPolicyTipCustomText = $Tip
                        [void]$diffs.Add([ordered]@{ field = 'rule policy tip text'; live = $rs.tip; wanted = $Tip })
                    }
                    $liveAlert = ($rs.alert | Sort-Object) -join '|'
                    $wantAlertKey = (($WantAlert | ForEach-Object { $_.ToLowerInvariant() }) | Sort-Object) -join '|'
                    if ($CompareAlert -and ($liveAlert -cne $wantAlertKey)) {
                        $ruleSet.GenerateAlert = $WantAlert
                        [void]$diffs.Add([ordered]@{ field = 'rule alert recipients'; live = ($rs.alert -join ', '); wanted = ($WantAlert -join ', ') })
                    }
                    if ($rs.block -ne $false) {
                        $ruleSet.BlockAccess = $false
                        [void]$diffs.Add([ordered]@{ field = 'rule block access'; live = [string]$rs.block; wanted = 'False' })
                    }
                }
            }
            if ($diffs.Count -gt 0 -and -not $Overwrite) {
                # Print-then-change: an existing policy or rule is never rewritten without --overwrite-rule.
                $result.status = 'needs-overwrite'
                $result.reason = 'the live policy or rule differs from the definition; nothing was changed'
                $result.differences = @($diffs)
                $result.changes = @()
                Save-Result
                $exitCode = 4
            } else {
                if (-not $cur) {
                    New-DlpCompliancePolicy -Name $PolicyName -Comment $Comment -PowerBIDlpLocation @($WorkspaceId) -Mode $Mode | Out-Null
                    [void]$changes.Add('created policy')
                } elseif ($policySet.Count -gt 1) {
                    Set-DlpCompliancePolicy @policySet | Out-Null
                    [void]$changes.Add('updated policy (' + (($policySet.Keys | Where-Object { $_ -ne 'Identity' } | Sort-Object) -join ', ') + ')')
                }
                if ($rules.Count -eq 0) {
                    New-DlpComplianceRule -Name $DefaultRuleName -Policy $PolicyName -ContentContainsSensitiveInformation $SitSpec -NotifyUser $NotifyUser -NotifyPolicyTipCustomText $Tip -GenerateAlert $WantAlert -BlockAccess $false | Out-Null
                    [void]$changes.Add('created rule')
                } elseif ($ruleSet -and $ruleSet.Count -gt 1) {
                    Set-DlpComplianceRule @ruleSet | Out-Null
                    [void]$changes.Add('updated rule (' + (($ruleSet.Keys | Where-Object { $_ -ne 'Identity' } | Sort-Object) -join ', ') + ')')
                }
                $result.changes = @($changes)
                if ($changes.Count -eq 0) {
                    $result.status = 'no-change'
                } else {
                    $result.status = 'changed'
                    $afterPolicy = Get-DlpCompliancePolicy | Where-Object { $_.Name -ceq $PolicyName } | Select-Object -First 1
                    $afterRules = @(Get-DlpComplianceRule -Policy $PolicyName)
                    $result.after = [ordered]@{
                        policy = $(if ($afterPolicy) { Get-PolicyState $afterPolicy } else { $null })
                        rules = @($afterRules | ForEach-Object { Get-RuleState $_ })
                    }
                }
                Save-Result
                $exitCode = 0
            }
        }
"""

_STATUS_BODY = r"""
        $PolicyName = @@POLICY_NAME@@
        $DemoName = @@DEMO_NAME@@
        $Marker = @@MARKER@@
        $WorkspaceId = @@WORKSPACE@@
        $AuditDays = @@AUDIT_DAYS@@
        $ConnectAudit = @@CONNECT_AUDIT@@

        $all = @(Get-DlpCompliancePolicy)
        $policies = @($all | ForEach-Object {
            $s = Get-PolicyState $_
            $s['managed'] = (($_.Name -ceq $DemoName) -or ([string]$_.Comment).Contains($Marker))
            $s
        })
        $ruleStates = @()
        foreach ($p in $all) {
            foreach ($r in @(Get-DlpComplianceRule -Policy $p.Name)) { $ruleStates += , (Get-RuleState $r) }
        }
        $result.policies = $policies
        $result.rules = $ruleStates
        $result.policy = $(@($policies | Where-Object { $_.name -ceq $PolicyName }) | Select-Object -First 1)
        $result.policy_rules = @($ruleStates | Where-Object { $_.policy -ceq $PolicyName })

        $alertCmd = Get-Command -Name 'Get-Alert' -ErrorAction SilentlyContinue
        if ($alertCmd) {
            try {
                $alerts = @(Get-Alert -ErrorAction Stop)
                $result.alert_read = [ordered]@{ supported = $true; cmdlet = 'Get-Alert'; count = $alerts.Count }
            } catch {
                $result.alert_read = [ordered]@{ supported = $true; cmdlet = 'Get-Alert'; error = $_.Exception.Message }
            }
        } else {
            $result.alert_read = [ordered]@{ supported = $false; note = 'no alert read cmdlet in this module session; read alerts in the Purview portal' }
        }

        try {
            if ($ConnectAudit -and -not (Get-Command -Name 'Search-UnifiedAuditLog' -ErrorAction SilentlyContinue)) {
                # The audit search lives in Exchange Online, not in the compliance session.
                Connect-ExchangeOnline -DisableWAM -ShowBanner:$false -CommandName Search-UnifiedAuditLog
            }
            $end = Get-Date
            $start = $end.AddDays(-$AuditDays)
            $records = @(Search-UnifiedAuditLog -StartDate $start -EndDate $end -FreeText $PolicyName -ResultSize 100)
            $result.audit = [ordered]@{
                days = $AuditDays
                count = $records.Count
                records = @($records | Select-Object -First 20 | ForEach-Object {
                    [ordered]@{ created = [string]$_.CreationDate; operation = [string]$_.Operations; record_type = [string]$_.RecordType }
                })
            }
            # Rule matches have their own record type and need not carry the policy
            # name in a searchable field, so the text search above can miss them.
            $dlpRecords = @(Search-UnifiedAuditLog -StartDate $start -EndDate $end -RecordType PowerBIDlp -ResultSize 1000)
            $ours = @($dlpRecords | Where-Object {
                $data = [string]$_.AuditData
                $data.Contains($PolicyName) -or $data.Contains($WorkspaceId)
            })
            $result.audit.dlp_matches = [ordered]@{
                count = $ours.Count
                tenant_count = $dlpRecords.Count
                records = @($ours | Select-Object -First 20 | ForEach-Object {
                    $rec = $_
                    # Name the matched item when AuditData is JSON (it is in the service).
                    $item = ''
                    try {
                        $j = [string]$rec.AuditData | ConvertFrom-Json -ErrorAction Stop
                        $item = [string](@($j.ItemName, $j.ArtifactName, $j.ObjectId) | Where-Object { $_ } | Select-Object -First 1)
                    } catch { }
                    [ordered]@{ created = [string]$rec.CreationDate; operation = [string]$rec.Operations; item = $item }
                })
            }
        } catch {
            $result.audit = [ordered]@{ days = $AuditDays; error = $_.Exception.Message }
        }
        $result.status = 'ok'
        $result.checked_utc = (Get-Date).ToUniversalTime().ToString('o')
        Save-Result
        $exitCode = 0
"""


_PLACEHOLDER_RE = re.compile(r"@@([A-Z_]+)@@")


def _fill(template: str, values: dict[str, str]) -> str:
    """Substitute every placeholder in one pass, so a value that itself contains
    ``@@KEY@@`` is never substituted again."""
    return _PLACEHOLDER_RE.sub(lambda m: values.get(m.group(1), m.group(0)), template)


def _ps_bool(value: bool) -> str:
    return "$true" if value else "$false"


def build_apply_script(
    d: DlpDefinition,
    result_path: Path,
    snapshot_path: Path,
    overwrite: bool = False,
) -> str:
    validate_scope(d.workspace_id)
    values = {
        "POLICY_NAME": ps_quote(d.policy_name),
        "DEMO_NAME": ps_quote(DEMO_POLICY_NAME),
        "MARKER": ps_quote(MARKER),
        "COMMENT": ps_quote(d.comment),
        "MODE": ps_quote(d.mode),
        "WORKSPACE": ps_quote(d.workspace_id),
        "RULE_NAME": ps_quote(d.rule_name or DEFAULT_RULE_NAME),
        "WANT_SITS": ps_list(d.sit_names),
        "SIT_SPEC": _sit_literal(d.sensitive_types),
        "TIP": ps_quote(d.new_rule_tip),
        "ALERT": ps_list(list(d.new_rule_alert)),
        "NOTIFY": ps_list(list(d.notify_user)),
        "COMPARE_TIP": _ps_bool(d.tip_text is not None),
        "COMPARE_ALERT": _ps_bool(d.alert_recipients is not None),
        "OVERWRITE": _ps_bool(overwrite),
        "SNAPSHOT": ps_quote(str(snapshot_path)),
    }
    head = _fill(_HEADER, {"RESULT": ps_quote(str(result_path))})
    return head + _BODY_OPEN + _fill(_APPLY_BODY, values) + _BODY_CLOSE


def build_status_script(
    d: DlpDefinition,
    result_path: Path,
    audit_days: int = 14,
    connect_audit: bool = False,
) -> str:
    values = {
        "POLICY_NAME": ps_quote(d.policy_name),
        "DEMO_NAME": ps_quote(DEMO_POLICY_NAME),
        "MARKER": ps_quote(MARKER),
        "WORKSPACE": ps_quote(d.workspace_id),
        "AUDIT_DAYS": str(int(audit_days)),
        "CONNECT_AUDIT": _ps_bool(connect_audit),
    }
    head = _fill(_HEADER, {"RESULT": ps_quote(str(result_path))})
    return head + _BODY_OPEN + _fill(_STATUS_BODY, values) + _BODY_CLOSE


# --------------------------------------------------------------------- execution
def _stamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")


def snapshot_path(snapdir: Path | None = None) -> Path:
    """A fresh timestamped snapshot path; refuses a name that already exists."""
    snapdir = snapdir or SNAPSHOT_DIR
    snapdir.mkdir(parents=True, exist_ok=True)
    final = snapdir / f"dlp-{_stamp()}.json"
    if final.exists():
        raise DlpError(f"snapshot {final.name} already exists")
    return final


def write_script(name: str, text: str, scriptdir: Path | None = None) -> Path:
    scriptdir = scriptdir or SCRIPT_DIR
    scriptdir.mkdir(parents=True, exist_ok=True)
    final = scriptdir / name
    fd, tmp = tempfile.mkstemp(dir=scriptdir, prefix="script.", suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8-sig", newline="\r\n") as fh:
        fh.write(text)
    os.replace(tmp, final)
    return final


def _run_pwsh(argv: list[str]) -> int:
    """Run a PowerShell script (interactive sign-in needs the console)."""
    return subprocess.run(argv, check=False).returncode


Runner = Callable[[list[str]], int]


def find_pwsh() -> str:
    exe = shutil.which("pwsh")
    if not exe:
        raise DlpError(f"pwsh was not found. {INSTALL_HELP}")
    return exe


def run_script(
    script: Path, result_path: Path, runner: Runner | None = None
) -> dict[str, Any]:
    """Run one script in one PowerShell session; return its JSON result."""
    runner = runner or _run_pwsh
    exe = find_pwsh() if runner is _run_pwsh else "pwsh"
    result_path.unlink(missing_ok=True)
    code = runner(
        [exe, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(script)]
    )
    if not result_path.is_file():
        raise DlpError(
            f"the script wrote no result (exit code {code}); nothing was verified"
        )
    data = json.loads(result_path.read_text(encoding="utf-8-sig"))
    data["exit_code"] = code
    return data  # type: ignore[no-any-return]


def _print_definition(d: DlpDefinition | None, settings: Settings) -> None:
    ws = d.workspace_id if d else "<isolated-workspace-id: not available>"
    name = d.policy_name if d else (settings.policy_name or DEMO_POLICY_NAME)
    print(f"Policy:  {name}")
    print(
        f"  scope: -PowerBIDlpLocation {ws} (this workspace only; nothing tenant-wide)"
    )
    print(f"  mode:  {d.mode if d else (settings.mode or 'Enable')}")
    dd = d or DlpDefinition(workspace_id="")
    print(
        "Rule:    "
        + (dd.rule_name or f"(live rule's name kept; '{DEFAULT_RULE_NAME}' if none)")
    )
    for s in dd.sensitive_types:
        print(
            f"  detects: {s.name} (count >= {s.min_count}, confidence {s.min_confidence}-{s.max_confidence})"
        )
    if dd.tip_text is None:
        print(f"  tip:     (live tip kept; '{DEFAULT_TIP_TEXT}' only on a new rule)")
    else:
        print(f"  tip:     {dd.tip_text}")
    if dd.alert_recipients is None:
        print("  alert:   (live recipients kept; SiteAdmin only on a new rule)")
    else:
        print(f"  alert:   {', '.join(dd.alert_recipients)}")
    print(f"  block:   {dd.block_access} (no restriction)")
    print("Endorsement has no API path: it stays a portal step (see governance.py).")


# ---------------------------------------------------------------------- commands
def cmd_plan(args: argparse.Namespace) -> int:
    settings = load_settings(args.workspace_id)
    if not settings.workspace_id:
        print(
            "No isolated workspace id is available. Pass --workspace-id, set "
            f"{ENV_WORKSPACE_ID}, put dlp.workspace_id in {gov.LOCAL_PATH}, or deploy "
            f"'{ISOLATED_USE_CASE}' so the deploy state records it."
        )
        _print_definition(None, settings)
        return EXIT_USAGE
    try:
        d = build_definition(settings)
    except DlpError as exc:
        print(f"error: {exc}")
        return EXIT_USAGE
    _print_definition(d, settings)
    result = SCRIPT_DIR / "apply-result.json"
    script = build_apply_script(
        d,
        result,
        SNAPSHOT_DIR / "dlp-<timestamp>.json",
        overwrite=bool(getattr(args, "overwrite_rule", False)),
    )
    path = write_script("apply.ps1", script)
    print(f"\nPlan only: nothing was run. Script written to {path}:\n")
    print(script)
    print("Next: dlp apply --apply (one interactive sign-in).")
    return EXIT_OK


def cmd_apply(args: argparse.Namespace, runner: Runner | None = None) -> int:
    if not args.apply:
        print("Refusing to apply without --apply. Run 'plan' to see what would change.")
        return EXIT_USAGE
    settings = load_settings(args.workspace_id)
    snap: Path | None = None
    try:
        d = build_definition(settings)
        snap = snapshot_path()
        result_path = SCRIPT_DIR / "apply-result.json"
        overwrite = bool(getattr(args, "overwrite_rule", False))
        script = write_script(
            "apply.ps1", build_apply_script(d, result_path, snap, overwrite)
        )
        _print_definition(d, settings)
        print(f"\nRunning {script} (sign in in the browser when asked).")
        res = run_script(script, result_path, runner)
    except DlpError as exc:
        print(f"error: {exc}")
        if snap is not None and snap.is_file():
            print(
                f"A rollback snapshot was written: {snap}. The run stopped after it, "
                "so changes may have been made: run 'status' to see the live state."
            )
        return EXIT_MISSING_TOOL if "pwsh was not found" in str(exc) else EXIT_FAILED
    return report_apply(res, d)


_COMPARED = (
    "Compared: policy mode, name or comment marker, scope (workspace ids), that the "
    "rule has each wanted sensitive info type by name (extra types are kept; "
    "confidence and minimum count are not compared), rule enabled, block access; tip "
    "text and alert recipients only when set under dlp: in the local config."
)


def report_apply(res: dict[str, Any], d: DlpDefinition) -> int:
    status = res.get("status")
    if status == "module-missing":
        print(f"error: ExchangeOnlineManagement is not installed. {INSTALL_HELP}")
        return EXIT_MISSING_TOOL
    if res.get("snapshot"):
        print(f"Rollback snapshot: {res['snapshot']}")
    before = res.get("before")
    if status == "refused":
        print(f"REFUSED: {res.get('reason')}")
        return EXIT_FAILED
    if status == "scope-unknown":
        print(f"STOPPED, scope unknown: {res.get('reason')}")
        print("Nothing was changed and nothing was re-added.")
        return EXIT_SCOPE_UNKNOWN
    if status == "needs-overwrite":
        print(f"NOT CHANGED: {res.get('reason')}.")
        print(_COMPARED)
        for row in res.get("differences") or []:
            print(
                f"  - {row.get('field')}: live {row.get('live')!r}"
                f" -> wanted {row.get('wanted')!r}"
            )
        print("Review the differences, then re-run with --apply --overwrite-rule.")
        return EXIT_NEEDS_OVERWRITE
    if status == "error":
        print(f"error: {res.get('reason')}")
        made = res.get("changes") or []
        if made:
            print("PARTIAL RUN: changes made before the failure: " + ", ".join(made))
            print(
                "The live policy is half changed. Review it, or roll back from the "
                f"snapshot: {res.get('snapshot')}"
            )
        return EXIT_FAILED
    diffs = diff_state(before, d)
    if status == "no-change":
        print(
            f"no change: the compared fields already match the definition. {_COMPARED}"
        )
        if diffs:
            print("warning: the Python comparison still differs:")
            for line in diffs:
                print(f"  - {line}")
        return EXIT_OK
    print("Differences found and applied:")
    for line in diffs or ["(none computed)"]:
        print(f"  - {line}")
    print("Changes made: " + ", ".join(res.get("changes") or []))
    left = diff_state(res.get("after"), d)
    if left:
        print("Read-back still differs from the definition:")
        for line in left:
            print(f"  - {line}")
        return EXIT_FAILED
    print(f"Read-back matches on the compared fields. {_COMPARED}")
    return EXIT_OK


def cmd_status(args: argparse.Namespace, runner: Runner | None = None) -> int:
    settings = load_settings(args.workspace_id)
    try:
        d = build_definition(settings)
        result_path = SCRIPT_DIR / "status-result.json"
        script = write_script(
            "status.ps1",
            build_status_script(
                d, result_path, connect_audit=getattr(args, "audit", False)
            ),
        )
        print(f"Running {script} (read-only; sign in in the browser when asked).")
        res = run_script(script, result_path, runner)
    except DlpError as exc:
        print(f"error: {exc}")
        return EXIT_MISSING_TOOL if "pwsh was not found" in str(exc) else EXIT_USAGE
    if res.get("status") == "module-missing":
        print(f"error: ExchangeOnlineManagement is not installed. {INSTALL_HELP}")
        return EXIT_MISSING_TOOL
    if res.get("status") != "ok":
        print(f"error: {res.get('reason')}")
        return EXIT_FAILED
    managed = [p for p in res.get("policies") or [] if p.get("managed")]
    print(f"Checked at {res.get('checked_utc')}")
    print(
        f"Policies: {len(res.get('policies') or [])} in the tenant, {len(managed)} created by this repo"
    )
    for p in managed:
        print(f"  {p.get('name')}: mode {p.get('mode')}, scope {p.get('locations')}")
    for r in res.get("policy_rules") or []:
        sits = "(condition could not be read)" if r.get("unreadable") else r.get("sits")
        print(
            f"  rule {r.get('name')}: detects {sits}, alert {r.get('alert')}, block {r.get('block')}, disabled {r.get('disabled')}"
        )
    print(f"Alerts: {json.dumps(res.get('alert_read'))}")
    audit = res.get("audit") or {}
    print(
        f"Audit records (last {audit.get('days')} days): {audit.get('count', audit.get('error'))}"
    )
    if "dlp_matches" in audit:
        found = audit["dlp_matches"]
        print(
            f"DLP rule matches: {found.get('count')} for this policy or workspace, {found.get('tenant_count')} in the tenant"
        )
        for rec in found.get("records") or []:
            item = rec.get("item") or "item not named in the record"
            print(f"  {rec.get('created')} {rec.get('operation')}: {item}")
    return EXIT_OK


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="python -m scripts.demo_deploy.dlp",
        description=__doc__.split("\n")[0] if __doc__ else None,
    )
    sub = p.add_subparsers(dest="cmd", required=True)
    for name, helptext in (
        ("plan", "print the policy and script; no network call (default behaviour)"),
        ("apply", "snapshot, compare and change the policy (needs --apply)"),
        ("status", "read the policy, rule, alerts and audit records"),
    ):
        sp = sub.add_parser(name, help=helptext)
        sp.add_argument(
            "--workspace-id",
            help="isolated workspace GUID (else config, env or deploy state)",
        )
        if name == "status":
            sp.add_argument(
                "--audit",
                action="store_true",
                help="also search the audit log (a second sign-in, Exchange Online)",
            )
        if name == "apply":
            sp.add_argument(
                "--apply", action="store_true", help="really change Purview"
            )
            sp.add_argument(
                "--overwrite-rule",
                action="store_true",
                help="with --apply: change an existing policy or rule that differs",
            )
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.cmd == "plan":
            return cmd_plan(args)
        if args.cmd == "apply":
            return cmd_apply(args)
        return cmd_status(args)
    except DlpError as exc:
        print(f"error: {exc}")
        return EXIT_USAGE


if __name__ == "__main__":
    raise SystemExit(main())
